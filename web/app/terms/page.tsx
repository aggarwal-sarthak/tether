import Navbar from "../../components/Navbar";
import Footer from "../../components/Footer";
import { SUPPORT_INVITE_URL } from "../../lib/api";
import { pageMetadata } from "../../lib/metadata";

export const metadata = pageMetadata(
  "Terms of Service",
  "The terms that apply when you use Tether.",
  "/terms"
);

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

/** Stable ids for the on-this-page links. */
function slug(title: string): string {
  return title.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
}

export default function TermsPage() {
  return (
    <div className="flex min-h-screen flex-col">
      <Navbar />
      <main id="main" className="flex-1">
        <div className="shell pb-16 pt-28 sm:pt-32">
          <div className="mx-auto max-w-5xl">
            <div className="max-w-2xl">
              <p className="eyebrow mb-3">Legal</p>
              <h1 className="h-page">Terms of Service</h1>
              <p className="lede mt-3">Last updated July 22, 2026. By using Tether, you agree to these terms.</p>
            </div>

            <div className="mt-12 grid gap-10 md:grid-cols-[1fr_15rem] md:gap-12">
              <div className="order-2 min-w-0 space-y-10 md:order-1">
                {SECTIONS.map((section) => (
                  <section key={section.title} id={slug(section.title)} className="scroll-mt-24">
                    <h2 className="font-display text-xl font-bold text-ink">{section.title}</h2>
                    <ul className="mt-4 space-y-3">
                      {section.body.map((line) => (
                        <li
                          key={line}
                          className="border-l-2 border-line pl-4 text-sm leading-relaxed text-ink-2"
                        >
                          {line}
                        </li>
                      ))}
                    </ul>
                  </section>
                ))}

                <div className="rule pt-8">
                  <p className="text-sm text-ink-2">
                    Questions about these terms? Ask in the{" "}
                    <a href={SUPPORT_INVITE_URL} className="font-medium text-brand hover:underline">
                      support server
                    </a>
                    .
                  </p>
                </div>
              </div>

              {/* Sticky contents: these documents are long, and readers usually
                  arrive looking for one specific section. */}
              <nav aria-label="On this page" className="order-1 md:order-2">
                <div className="md:sticky md:top-24">
                  <p className="mb-3 text-[11px] font-semibold uppercase tracking-[0.14em] text-ink-3">
                    On this page
                  </p>
                  <ul className="space-y-1 border-l border-line">
                    {SECTIONS.map((section) => (
                      <li key={section.title}>
                        <a
                          href={`#${slug(section.title)}`}
                          className="-ml-px block border-l-2 border-transparent py-1.5 pl-3 text-[13px] text-ink-2 transition-colors hover:border-brand hover:text-ink"
                        >
                          {section.title}
                        </a>
                      </li>
                    ))}
                  </ul>
                </div>
              </nav>
            </div>
          </div>
        </div>
      </main>
      <Footer />
    </div>
  );
}
