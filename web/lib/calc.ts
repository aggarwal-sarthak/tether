type TokenType = "num" | "name" | "op";

interface Token {
  type: TokenType;
  value: string | number;
}

const FUNCTIONS: Record<string, (...args: number[]) => number> = {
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

function gcdPair(a: number, b: number): number {
  return b === 0 ? a : gcdPair(b, a % b);
}

const CONSTANTS: Record<string, number> = { pi: Math.PI, e: Math.E, tau: Math.PI * 2, inf: Infinity };

function tokenize(expr: string): Token[] {
  const tokens: Token[] = [];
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
  tokens: Token[];
  pos: number;

  constructor(tokens: Token[]) {
    this.tokens = tokens;
    this.pos = 0;
  }

  peek(): Token | undefined {
    return this.tokens[this.pos];
  }

  next(): Token | undefined {
    return this.tokens[this.pos++];
  }

  expect(value: string): void {
    const t = this.next();
    if (!t || t.value !== value) throw new Error(`Expected "${value}"`);
  }

  parseExpression(): number {
    let left = this.parseTerm();
    while (this.peek() && ["+", "-"].includes(this.peek()!.value as string)) {
      const op = this.next()!.value;
      const right = this.parseTerm();
      left = op === "+" ? left + right : left - right;
    }
    return left;
  }

  parseTerm(): number {
    let left = this.parseUnary();
    while (this.peek() && ["*", "/", "//", "%"].includes(this.peek()!.value as string)) {
      const op = this.next()!.value;
      const right = this.parseUnary();
      if (op === "*") left *= right;
      else if (op === "/") left /= right;
      else if (op === "//") left = Math.floor(left / right);
      else left %= right;
    }
    return left;
  }

  parseUnary(): number {
    if (this.peek() && this.peek()!.value === "-") {
      this.next();
      return -this.parseUnary();
    }
    if (this.peek() && this.peek()!.value === "+") {
      this.next();
      return this.parseUnary();
    }
    return this.parsePower();
  }

  parsePower(): number {
    const base = this.parseAtom();
    if (this.peek() && this.peek()!.value === "**") {
      this.next();
      return Math.pow(base, this.parseUnary());
    }
    return base;
  }

  parseAtom(): number {
    const t = this.next();
    if (!t) throw new Error("Unexpected end of expression");

    if (t.type === "num") return t.value as number;

    if (t.type === "name") {
      const name = t.value as string;
      if (this.peek() && this.peek()!.value === "(") {
        this.next();
        const args: number[] = [];
        if (this.peek() && this.peek()!.value !== ")") {
          args.push(this.parseExpression());
          while (this.peek() && this.peek()!.value === ",") {
            this.next();
            args.push(this.parseExpression());
          }
        }
        this.expect(")");
        if (!Object.hasOwn(FUNCTIONS, name)) throw new Error(`Unknown function "${name}"`);
        return FUNCTIONS[name](...args);
      }
      if (Object.hasOwn(CONSTANTS, name)) return CONSTANTS[name];
      throw new Error(`Unknown name "${name}"`);
    }

    if (t.value === "(") {
      const v = this.parseExpression();
      this.expect(")");
      return v;
    }

    throw new Error(`Unexpected token "${t.value}"`);
  }
}

export function safeEval(expr: string): number {
  const tokens = tokenize(expr);
  if (tokens.length === 0) throw new Error("Empty expression");
  const parser = new Parser(tokens);
  const result = parser.parseExpression();
  if (parser.pos !== tokens.length) throw new Error("Unexpected trailing input");
  if (typeof result !== "number" || Number.isNaN(result)) throw new Error("Could not evaluate that expression");
  return result;
}

export function formatResult(result: number): string {
  if (Number.isInteger(result) && Math.abs(result) < 1e15) return String(result);
  return result.toPrecision(10).replace(/\.?0+$/, "").replace(/\.?0+e/, "e");
}
