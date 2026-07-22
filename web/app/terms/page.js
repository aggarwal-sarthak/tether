import Navbar from "../../components/Navbar";
import Footer from "../../components/Footer";

export const metadata = {
  title: "Terms of Service - Tether",
  description: "The terms that apply when you use Tether.",
  openGraph: {
    title: "Terms of Service - Tether",
    description: "The terms that apply when you use Tether.",
    url: "/terms",
  },
};

const SECTIONS = [
  {
    title: "Using Tether",
    body: [
      "Tether is a free Discord bot providing moderation, admin, utility, and Valorant stat commands. There is no premium tier or paid feature.",
      "You must meet Discord's own age and account requirements to use Discord, and by extension Tether.",
      "Server admins choose which modules and commands are enabled. Adding or removing Tether from a server is entirely up to that server's owner or admins.",
    ],
  },
  {
    title: "Acceptable use",
    body: [
      "Don't use Tether to violate Discord's Terms of Service or Community Guidelines.",
      "Don't attempt to exploit, abuse, or circumvent Tether's rate limits, cooldowns, or permission checks.",
      "Moderation commands (ban, kick, purge, lock, and similar) act using the permissions your server grants Tether. Misuse of those commands within your own server is your responsibility, not Tether's.",
    ],
  },
  {
    title: "Third-party dependencies",
    body: [
      "Tether relies on Discord's API, HenrikDev's unofficial Valorant API, and Google Gemini for AI summaries. If any of these services are down, degraded, or change their terms, the related Tether features may stop working without notice.",
    ],
  },
  {
    title: "No warranty",
    body: [
      "Tether is provided as is, without warranty of any kind, including uptime, accuracy of Valorant stats pulled from a third-party API, or fitness for a particular purpose.",
      "This is a free, independently run bot, not a commercial service with a guaranteed SLA.",
    ],
  },
  {
    title: "Limitation of liability",
    body: [
      "To the fullest extent permitted by law, Tether's operator is not liable for any indirect, incidental, or consequential damages arising from use of, or inability to use, the bot.",
    ],
  },
  {
    title: "Termination",
    body: [
      "Access to Tether may be restricted for individual users or servers found abusing the bot, without prior notice.",
      "You can remove Tether from your server at any time. Doing so deletes that server's stored settings, as described in the Privacy Policy.",
    ],
  },
  {
    title: "Changes",
    body: [
      "These terms may be updated as Tether's features change. Continued use of the bot after an update means you accept the revised terms.",
    ],
  },
  {
    title: "Governing law",
    body: ["These terms are governed by the laws of India."],
  },
];

export default function TermsPage() {
  return (
    <>
      <Navbar />
      <main>
        <section className="pt-32 pb-24 px-4 sm:px-6 lg:px-8">
          <div className="max-w-2xl mx-auto">
            <p className="eyebrow">Legal</p>
            <h1 className="text-4xl md:text-5xl font-semibold text-white mb-4">Terms of Service</h1>
            <p className="text-zinc-400 mb-16">
              Last updated July 22, 2026. By using Tether, you agree to these terms.
            </p>

            <div className="space-y-14">
              {SECTIONS.map((section) => (
                <div key={section.title}>
                  <h2 className="text-xl font-semibold text-white mb-4">{section.title}</h2>
                  <ul className="space-y-3">
                    {section.body.map((line) => (
                      <li key={line} className="text-zinc-400 leading-relaxed pl-4 border-l border-zinc-800">
                        {line}
                      </li>
                    ))}
                  </ul>
                </div>
              ))}
            </div>

            <div className="mt-16 pt-8 border-t border-zinc-800/60">
              <p className="text-zinc-400">
                Questions about these terms? Ask in the{" "}
                <a href="https://discord.gg/5UqVvZj" className="text-brand underline hover:text-brand-light">
                  support server
                </a>
                .
              </p>
            </div>
          </div>
        </section>
      </main>
      <Footer />
    </>
  );
}
