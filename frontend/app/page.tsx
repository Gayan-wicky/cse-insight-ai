
"use client";

import { useEffect, useState } from "react";

type Company = {
  name: string;
  ticker: string;
  exchange: string;
};

type ReportResult = {
  message: string;
  filename: string;
  page_count: number;
  extracted_characters: number;
  text_preview: string;
};

export default function Home() {
  const [companies, setCompanies] = useState<Company[]>([]);
  const [status, setStatus] = useState("Connecting...");
  const [loading, setLoading] = useState(true);

  const [file, setFile] = useState<File | null>(null);
  const [uploading, setUploading] = useState(false);
  const [report, setReport] = useState<ReportResult | null>(null);
  const [uploadError, setUploadError] = useState("");

  useEffect(() => {
    async function loadCompanies() {
      try {
        const response = await fetch(
          "http://localhost:8000/api/companies"
        );

        if (!response.ok) throw new Error();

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

  async function uploadReport() {
    if (!file) {
      setUploadError("Please select an annual report PDF.");
      return;
    }

    if (!file.name.toLowerCase().endsWith(".pdf")) {
      setUploadError("Only PDF files are accepted.");
      return;
    }

    setUploading(true);
    setUploadError("");
    setReport(null);

    try {
      const formData = new FormData();
      formData.append("file", file);

      const response = await fetch(
        "http://localhost:8000/api/reports/upload",
        {
          method: "POST",
          body: formData,
        }
      );

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.detail || "Upload failed.");
      }

      setReport(data);
    } catch (error) {
      setUploadError(
        error instanceof Error
          ? error.message
          : "Something went wrong."
      );
    } finally {
      setUploading(false);
    }
  }

  return (
    <main className="min-h-screen bg-slate-950 text-white">
      <nav className="border-b border-slate-800 px-8 py-5">
        <div className="mx-auto max-w-6xl">
          <h1 className="text-2xl font-bold text-emerald-400">
            CSE Insight AI
          </h1>
          <p className="text-sm text-slate-400">
            Financial Intelligence Platform
          </p>
        </div>
      </nav>

      <section className="mx-auto max-w-6xl px-8 py-12">
        <p className="font-semibold text-emerald-400">
          COLOMBO STOCK EXCHANGE
        </p>

        <h2 className="mt-3 text-4xl font-bold">
          Understand companies.
          <br />
          Analyze financial performance.
        </h2>

        <p className="mt-5 max-w-2xl text-slate-400">
          Explore company information and analyze annual
          reports using AI-powered financial research tools.
        </p>

        <div className="mt-8 rounded-xl border border-slate-800 bg-slate-900 p-5">
          <h3 className="font-semibold">Backend connection</h3>
          <p className="mt-2 text-sm text-slate-300">
            {loading ? "Checking..." : status}
          </p>
        </div>

        <section className="mt-12">
          <h3 className="text-2xl font-bold">
            Annual Report Analyzer
          </h3>

          <p className="mt-2 text-slate-400">
            Upload a company's annual report in PDF format.
          </p>

          <div className="mt-6 rounded-xl border border-slate-800 bg-slate-900 p-6">
            <label className="mb-3 block font-medium">
              Select annual report PDF
            </label>

            <input
              type="file"
              accept=".pdf,application/pdf"
              onChange={(event) => {
                setFile(event.target.files?.[0] || null);
                setReport(null);
                setUploadError("");
              }}
              className="block w-full text-sm text-slate-300 file:mr-4 file:rounded-lg file:border-0 file:bg-emerald-500 file:px-4 file:py-2 file:font-semibold file:text-slate-950"
            />

            {file && (
              <p className="mt-3 text-sm text-slate-400">
                Selected: {file.name}
              </p>
            )}

            <button
              onClick={uploadReport}
              disabled={!file || uploading}
              className="mt-5 rounded-lg bg-emerald-500 px-6 py-3 font-semibold text-slate-950 hover:bg-emerald-400 disabled:cursor-not-allowed disabled:opacity-50"
            >
              {uploading ? "Processing PDF..." : "Upload and Analyze"}
            </button>

            {uploadError && (
              <p className="mt-4 text-sm text-red-400">
                {uploadError}
              </p>
            )}

            {report && (
              <div className="mt-6 rounded-lg border border-emerald-700 bg-emerald-950/30 p-5">
                <h4 className="text-lg font-bold text-emerald-400">
                  PDF processed successfully!
                </h4>

                <div className="mt-4 grid gap-4 sm:grid-cols-3">
                  <div>
                    <p className="text-sm text-slate-400">Filename</p>
                    <p className="break-all font-medium">
                      {report.filename}
                    </p>
                  </div>

                  <div>
                    <p className="text-sm text-slate-400">Pages</p>
                    <p className="text-2xl font-bold">
                      {report.page_count}
                    </p>
                  </div>

                  <div>
                    <p className="text-sm text-slate-400">
                      Extracted characters
                    </p>
                    <p className="text-2xl font-bold">
                      {report.extracted_characters.toLocaleString()}
                    </p>
                  </div>
                </div>

                <h5 className="mt-6 font-semibold">
                  Extracted text preview
                </h5>

                <pre className="mt-3 max-h-80 overflow-auto whitespace-pre-wrap rounded-lg bg-slate-950 p-4 text-xs leading-6 text-slate-300">
                  {report.text_preview}
                </pre>
              </div>
            )}
          </div>
        </section>

        <section className="mt-12">
          <h3 className="text-2xl font-bold">
            Company Explorer
          </h3>

          {loading ? (
            <p className="mt-4 text-slate-400">Loading...</p>
          ) : (
            <div className="mt-5 grid gap-5 md:grid-cols-2">
              {companies.map((company) => (
                <article
                  key={company.ticker}
                  className="rounded-xl border border-slate-800 bg-slate-900 p-6"
                >
                  <h4 className="text-xl font-semibold">
                    {company.name}
                  </h4>
                  <p className="mt-2 text-emerald-400">
                    {company.ticker}
                  </p>
                  <p className="mt-2 text-sm text-slate-400">
                    {company.exchange}
                  </p>
                </article>
              ))}
            </div>
          )}
        </section>
      </section>

      <footer className="border-t border-slate-800 p-6 text-center text-sm text-slate-500">
        CSE Insight AI | Academic Project
      </footer>
    </main>
  );
}
