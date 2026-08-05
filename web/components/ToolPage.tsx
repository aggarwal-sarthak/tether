import type { ReactNode } from "react";
import Navbar from "./Navbar";
import Footer from "./Footer";
import { INVITE_URL } from "../lib/api";

interface ToolPageProps {
  title: string;
  description: ReactNode;
  children: ReactNode;
}

export default function ToolPage({ title, description, children }: ToolPageProps) {
  return (
    <>
      <Navbar active="tools" />
      <main>
        <section className="pt-32 pb-24 px-4 sm:px-6 lg:px-8">
          <div className="max-w-lg mx-auto">
            <p className="eyebrow">Free tool</p>
            <h1 className="h1-page">{title}</h1>
            <p className="text-zinc-400 mb-10">{description}</p>

            {children}

            <div className="mt-16 pt-8 border-t border-white/10 text-center">
              <p className="text-zinc-400 mb-5">Want this without leaving Discord?</p>
              <a href={INVITE_URL} className="btn-primary px-6 py-3 font-medium inline-block">
                Add to Discord
              </a>
            </div>
          </div>
        </section>
      </main>
      <Footer />
    </>
  );
}
