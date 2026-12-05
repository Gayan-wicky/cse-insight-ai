
"use client";

import { useEffect, useState } from "react";

type Company = {
  name: string;
  ticker: string;
  exchange: string;
};

export default function Home() {
  const [companies, setCompanies] = useState<Company[]>([]);
  const [status, setStatus] = useState("Connecting...");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function loadCompanies() {
      try {
        const response = await fetch(
          "http://localhost:8000/api/companies"
        );

        if (!response.ok) {
          throw new Error("Backend request failed");
        }

        const data = await response.json();

        setCompanies(data.companies);
        setStatus("Backend connected successfully");
      } catch {
        setStatus("Backend connection failed");
      } finally {
        setLoading(false);
      }
    }

    loadCompanies();
  }, []);

  return (
    <main className="min-h-screen bg-slate-950 text-white">
      <nav className="border-b border-slate-800 px-8 py-5">
        <div className="mx-auto flex max-w-6xl items-center justify-between">
          <h1 className="text-2xl font-bold text-emerald-400">
            CSE Insight AI
          </h1>

          <span className="text-sm text-slate-400">
            Financial Intelligence Platform
          </span>
        </div>
      </nav>

      <section className="mx-auto max-w-6xl px-8 py-16">
        <p className="mb-3 font-semibold text-emerald-400">
          COLOMBO STOCK EXCHANGE
        </p>

        <h2 className="max-w-3xl text-4xl font-bold leading-tight md:text-5xl">
          Understand companies.
          <br />
          Analyze financial performance.
          <br />
          Make informed decisions.
        </h2>

        <p className="mt-6 max-w-2xl text-slate-400">
          An AI-powered platform designed to help users
          explore company information, understand annual
          reports and analyze financial performance.
        </p>

        <div className="mt-10 rounded-xl border border-slate-800 bg-slate-900 p-6">
          <h3 className="text-xl font-semibold">
            System connection
          </h3>

          <p className="mt-3 text-sm text-slate-300">
            {loading ? "Checking backend..." : status}
          </p>

          <div className="mt-3 flex items-center gap-2">
            <span
              className={`h-3 w-3 rounded-full ${
                status === "Backend connected successfully"
                  ? "bg-emerald-400"
                  : loading
                  ? "bg-yellow-400"
                  : "bg-red-500"
              }`}
            />
            <span className="text-sm text-slate-400">
              {loading ? "Checking" : status ===
              "Backend connected successfully" ? "Online" : "Offline"}
            </span>
          </div>
        </div>

        <div className="mt-12">
          <h3 className="text-2xl font-bold">
            Company Explorer
          </h3>

          <p className="mt-2 text-slate-400">
            Companies currently returned by our backend.
          </p>

          {loading ? (
            <p className="mt-6 text-slate-400">
              Loading companies...
            </p>
          ) : companies.length === 0 ? (
            <p className="mt-6 text-red-400">
              No companies available. Check the backend server.
            </p>
          ) : (
            <div className="mt-6 grid gap-5 md:grid-cols-2">
              {companies.map((company) => (
                <article
                  key={company.ticker}
                  className="rounded-xl border border-slate-800 bg-slate-900 p-6"
                >
                  <h4 className="text-xl font-semibold">
                    {company.name}
                  </h4>

                  <p className="mt-3 text-emerald-400">
                    {company.ticker}
                  </p>

                  <p className="mt-2 text-sm text-slate-400">
                    {company.exchange}
                  </p>
                </article>
              ))}
            </div>
          )}
        </div>
      </section>

      <footer className="border-t border-slate-800 px-8 py-6 text-center text-sm text-slate-500">
        CSE Insight AI | Academic Project | Demonstration Version
      </footer>
    </main>
  );
}
