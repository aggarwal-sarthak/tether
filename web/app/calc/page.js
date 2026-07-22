import CalcTool from "../../components/CalcTool";

export const metadata = {
  title: "Calculator - Tether",
  description: "Evaluate a math expression, from basic arithmetic to trig and logarithms. Free tool, no Discord bot required.",
  openGraph: {
    title: "Calculator - Tether",
    description: "Evaluate a math expression, from basic arithmetic to trig and logarithms. Free tool, no Discord bot required.",
    url: "/calc",
  },
};

export default function CalcPage() {
  return <CalcTool />;
}
