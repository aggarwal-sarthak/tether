import Navbar from "../../components/Navbar";
import Footer from "../../components/Footer";

export const metadata = {
  title: "Privacy Policy - Tether",
  description: "What Tether stores, why, and how to have your data removed.",
  openGraph: {
    title: "Privacy Policy - Tether",
    description: "What Tether stores, why, and how to have your data removed.",
    url: "/privacy",
  },
};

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

export default function PrivacyPage() {
  return (
    <>
      <Navbar />
      <main>
        <section className="pt-32 pb-24 px-4 sm:px-6 lg:px-8">
          <div className="max-w-2xl mx-auto">
            <p className="eyebrow">Legal</p>
            <h1 className="text-4xl md:text-5xl font-semibold text-white mb-4">Privacy Policy</h1>
            <p className="text-zinc-400 mb-16">
              Last updated July 22, 2026. This page covers what Tether stores, why, and how to have it removed.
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
                Questions about this policy or your data? Ask in the{" "}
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
