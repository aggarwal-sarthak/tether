interface CmdProps {
  /** Command name without the leading slash, e.g. "sticky set". */
  name: string;
  className?: string;
}

/**
 * The product's recurring motif: a slash-prefixed command, with the slash
 * always tinted brand. It makes command names instantly scannable in prose and
 * ties every page back to what you actually type in Discord.
 */
export default function Cmd({ name, className = "" }: CmdProps) {
  return (
    <code className={`cmd ${className}`}>
      <span className="text-brand" aria-hidden="true">/</span>
      {name}
    </code>
  );
}
