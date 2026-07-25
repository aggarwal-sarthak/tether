import type { Metadata } from "next";
import Navbar from "../components/Navbar";
import Footer from "../components/Footer";
import { INVITE_URL } from "../lib/api";

export const metadata: Metadata = {
  title: "Page Not Found - Tether",
  robots: { index: false, follow: false },
};

export default function NotFound() {
  return (
    <>
      <Navbar />
      <main>
      <section className="w-full min-h-[80vh] flex items-center justify-center px-4 sm:px-6 lg:px-8">
        <div className="max-w-md mx-auto text-center">
          <div className="text-6xl md:text-7xl font-semibold mb-4 text-white">404</div>
          <h1 className="text-2xl md:text-3xl font-semibold mb-4 text-white">Page not found</h1>
          <p className="text-zinc-400 mb-10">
            This page wandered off. Use <code className="text-brand">/help</code> in Discord, or head back home.
          </p>
          <div className="flex flex-col sm:flex-row gap-4 justify-center">
            <a href="/" className="btn-primary px-6 py-3 rounded-md font-medium">Back to Home</a>
            <a href={INVITE_URL} className="btn-secondary px-6 py-3 rounded-md font-medium">Add to Discord</a>
          </div>
        </div>
      </section>
      </main>
      <Footer />
    </>
  );
}
