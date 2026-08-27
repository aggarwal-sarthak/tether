import Navbar from "../../components/Navbar";
import Footer from "../../components/Footer";
import { SUPPORT_INVITE_URL } from "../../lib/api";
import { pageMetadata } from "../../lib/metadata";

export const metadata = pageMetadata(
  "Privacy Policy",
  "What Tether stores, why, and how to have your data removed.",
  "/privacy"
);

const SECTIONS = [
  {
    title: "What Tether stores",
    body: [
      "Server settings, such as your prefix, sticky messages, autonick templates, statusrole rules, and which modules or commands are turned on, are stored in one document per server.",
      "Reminders you set are stored until they fire, then automatically deleted 30 days after their due time regardless.",
      "AFK status is stored while you're marked away and removed once you send a message again or clear it manually.",
      "A linked Valorant account (Riot ID, region, platform, and PUUID) is stored per Discord user, independent of any single server, until you remove it yourself.",
    ],
  },
  {
    title: "What Tether does not store",
    body: [
      "Message content is never stored. Commands like summarize read recent messages to generate a response and don't save the text afterward.",
      "No data is sold, and none is shared beyond the third-party services below.",
    ],
  },
  {
    title: "Third-party services",
    body: [
      "Discord's API, to operate as a bot.",
      "HenrikDev's Valorant API, an unofficial third-party service, to fetch rank, match, and store data for the Valorant commands.",
      "Google Gemini, to generate AI summaries when you run /summarize. Only the channel messages needed for that summary are sent, and nothing is retained by Tether afterward.",
    ],
  },
  {
    title: "This website's free tools",
    body: [
      "The Color, Calculator, and QR tools on this site run entirely in your browser. Nothing you type into them is sent anywhere.",
      "The Define tool is different: it sends the word you look up directly from your browser to dictionaryapi.dev, a free public dictionary API, to fetch the definition. This is separate from the bot itself and happens only when you use that specific tool.",
    ],
  },
  {
    title: "Deletion",
    body: [
      "Removing Tether from a server deletes that server's stored settings automatically.",
      "Run /vaccount remove to delete a linked Valorant account immediately.",
      "For anything else, including a full data deletion request, reach out through the support server below.",
    ],
  },
];

/** Stable ids for the on-this-page links. */
function slug(title: string): string {
  return title.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "");
}

export default function PrivacyPage() {
  return (
    <div className="flex min-h-screen flex-col">
      <Navbar />
      <main id="main" className="flex-1">
        <div className="shell pb-16 pt-28 sm:pt-32">
          <div className="mx-auto max-w-5xl">
            <div className="max-w-2xl">
              <p className="eyebrow mb-3">Legal</p>
              <h1 className="h-page">Privacy Policy</h1>
              <p className="lede mt-3">Last updated July 22, 2026. What Tether stores, why it stores it, and how to have it removed.</p>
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
                    Questions about this policy or your data? Ask in the{" "}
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
