const FUNCTIONS = {
  sin: Math.sin,
  cos: Math.cos,
  tan: Math.tan,
  asin: Math.asin,
  acos: Math.acos,
  atan: Math.atan,
  atan2: Math.atan2,
  sqrt: Math.sqrt,
  abs: Math.abs,
  round: Math.round,
  floor: Math.floor,
  ceil: Math.ceil,
  log: (x, base) => (base === undefined ? Math.log(x) : Math.log(x) / Math.log(base)),
  log2: Math.log2,
  log10: Math.log10,
  exp: Math.exp,
  factorial: (n) => {
    if (n < 0 || !Number.isInteger(n)) throw new Error("factorial needs a non-negative integer");
    let r = 1;
    for (let i = 2; i <= n; i++) r *= i;
    return r;
  },
  gcd: (...ns) => ns.reduce((a, b) => (b === 0 ? a : gcdPair(b, a % b))),
  lcm: (...ns) => ns.reduce((a, b) => (a * b) / gcdPair(a, b)),
  min: Math.min,
  max: Math.max,
  sum: (...ns) => ns.reduce((a, b) => a + b, 0),
};

function gcdPair(a, b) {
  return b === 0 ? a : gcdPair(b, a % b);
}

const CONSTANTS = { pi: Math.PI, e: Math.E, tau: Math.PI * 2, inf: Infinity };

function tokenize(expr) {
  const tokens = [];
  let i = 0;
  while (i < expr.length) {
    const c = expr[i];
    if (/\s/.test(c)) {
      i++;
    } else if (/[0-9.]/.test(c)) {
      let j = i;
      while (j < expr.length && /[0-9.]/.test(expr[j])) j++;
      tokens.push({ type: "num", value: parseFloat(expr.slice(i, j)) });
      i = j;
    } else if (/[a-zA-Z_]/.test(c)) {
      let j = i;
      while (j < expr.length && /[a-zA-Z0-9_]/.test(expr[j])) j++;
      tokens.push({ type: "name", value: expr.slice(i, j) });
      i = j;
    } else if (c === "*" && expr[i + 1] === "*") {
      tokens.push({ type: "op", value: "**" });
      i += 2;
    } else if (c === "/" && expr[i + 1] === "/") {
      tokens.push({ type: "op", value: "//" });
      i += 2;
    } else if ("+-*/%(),".includes(c)) {
      tokens.push({ type: "op", value: c });
      i++;
    } else {
      throw new Error(`Unexpected character "${c}"`);
    }
  }
  return tokens;
}

class Parser {
  constructor(tokens) {
    this.tokens = tokens;
    this.pos = 0;
  }

  peek() {
    return this.tokens[this.pos];
  }

  next() {
    return this.tokens[this.pos++];
  }

  expect(value) {
    const t = this.next();
    if (!t || t.value !== value) throw new Error(`Expected "${value}"`);
  }

  parseExpression() {
    let left = this.parseTerm();
    while (this.peek() && ["+", "-"].includes(this.peek().value)) {
      const op = this.next().value;
      const right = this.parseTerm();
      left = op === "+" ? left + right : left - right;
    }
    return left;
  }

  parseTerm() {
    let left = this.parseUnary();
    while (this.peek() && ["*", "/", "//", "%"].includes(this.peek().value)) {
      const op = this.next().value;
      const right = this.parseUnary();
      if (op === "*") left *= right;
      else if (op === "/") left /= right;
      else if (op === "//") left = Math.floor(left / right);
      else left %= right;
    }
    return left;
  }

  parseUnary() {
    if (this.peek() && this.peek().value === "-") {
      this.next();
      return -this.parseUnary();
    }
    if (this.peek() && this.peek().value === "+") {
      this.next();
      return this.parseUnary();
    }
    return this.parsePower();
  }

  parsePower() {
    const base = this.parseAtom();
    if (this.peek() && this.peek().value === "**") {
      this.next();
      return Math.pow(base, this.parseUnary());
    }
    return base;
  }

  parseAtom() {
    const t = this.next();
    if (!t) throw new Error("Unexpected end of expression");

    if (t.type === "num") return t.value;

    if (t.type === "name") {
      if (this.peek() && this.peek().value === "(") {
        this.next();
        const args = [];
        if (this.peek() && this.peek().value !== ")") {
          args.push(this.parseExpression());
          while (this.peek() && this.peek().value === ",") {
            this.next();
            args.push(this.parseExpression());
          }
        }
        this.expect(")");
        if (!Object.hasOwn(FUNCTIONS, t.value)) throw new Error(`Unknown function "${t.value}"`);
        return FUNCTIONS[t.value](...args);
      }
      if (Object.hasOwn(CONSTANTS, t.value)) return CONSTANTS[t.value];
      throw new Error(`Unknown name "${t.value}"`);
    }

    if (t.value === "(") {
      const v = this.parseExpression();
      this.expect(")");
      return v;
    }

    throw new Error(`Unexpected token "${t.value}"`);
  }
}

export function safeEval(expr) {
  const tokens = tokenize(expr);
  if (tokens.length === 0) throw new Error("Empty expression");
  const parser = new Parser(tokens);
  const result = parser.parseExpression();
  if (parser.pos !== tokens.length) throw new Error("Unexpected trailing input");
  if (typeof result !== "number" || Number.isNaN(result)) throw new Error("Could not evaluate that expression");
  return result;
}

export function formatResult(result) {
  if (Number.isInteger(result) && Math.abs(result) < 1e15) return String(result);
  return result.toPrecision(10).replace(/\.?0+$/, "").replace(/\.?0+e/, "e");
}
