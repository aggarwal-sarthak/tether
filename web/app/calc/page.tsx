import CalcTool from "../../components/CalcTool";
import { pageMetadata } from "../../lib/metadata";

export const metadata = pageMetadata(
  "Calculator",
  "Evaluate a math expression, from basic arithmetic to trig and logarithms. Free tool, no Discord bot required.",
  "/calc"
);

export default function CalcPage() {
  return <CalcTool />;
}
