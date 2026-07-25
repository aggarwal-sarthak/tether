import { INVITE_URL, SUPPORT_INVITE_URL, VOTE_URL } from "../lib/api";

interface FooterProps {
  avatarUrl?: string | null;
}

export default function Footer({ avatarUrl }: FooterProps) {
  return (
    <footer className="border-t border-zinc-800/60 py-12 px-4 sm:px-6 lg:px-8">
      <div className="max-w-6xl mx-auto flex flex-col md:flex-row justify-between items-center gap-6">
        <div className="flex items-center gap-2">
          {avatarUrl ? (
            <img src={avatarUrl} alt="Tether" className="w-6 h-6 rounded object-cover" />
          ) : (
            <img src="/typhonbot.png" alt="Tether" className="w-6 h-6 object-contain" />
          )}
          <span className="text-sm text-zinc-400">© {new Date().getFullYear()} Tether</span>
        </div>
        <div className="flex flex-wrap justify-center gap-x-6 gap-y-2 text-sm text-zinc-400">
          <a href="/commands" className="hover:text-white transition-colors">Commands</a>
          <a href="/tools" className="hover:text-white transition-colors">Tools</a>
          <a href="/changelog" className="hover:text-white transition-colors">Changelog</a>
          <a href={VOTE_URL} className="hover:text-white transition-colors">Vote on Top.gg</a>
          <a href={SUPPORT_INVITE_URL} className="hover:text-white transition-colors">Support</a>
          <a href="/privacy" className="hover:text-white transition-colors">Privacy</a>
          <a href="/terms" className="hover:text-white transition-colors">Terms</a>
          <a href={INVITE_URL} className="hover:text-white transition-colors">Invite</a>
        </div>
      </div>
    </footer>
  );
}
