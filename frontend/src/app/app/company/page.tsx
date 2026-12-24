"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { apiClient } from "@/lib/api";
import { useAuth } from "@/context/AuthContext";
import { errorMessage, inputStyle, secondaryStyle } from "@/lib/subscriptions";
import { useUnsavedChanges } from "@/lib/useUnsavedChanges";
const fields = [["tax_id", "Tax / GST number"], ["email", "Billing email"], ["phone", "Phone"], ["address_line1", "Address line 1"], ["address_line2", "Address line 2"], ["city", "City"], ["state", "State"], ["postal_code", "Postal code"], ["country", "Country"]] as const;
type Details = {id: string; slug: string; name: string; version: number; issuer: Record<string,string>};
export default function CompanySettings() {
  const {user, refreshUser} = useAuth(); const [form, setForm] = useState<Details | null>(null);
  const [baseline, setBaseline] = useState(""); const [error, setError] = useState(""); const [message, setMessage] = useState(""); const [busy, setBusy] = useState(false); const [retry, setRetry] = useState(0);
  useUnsavedChanges(Boolean(form && baseline && JSON.stringify(form) !== baseline));
  useEffect(() => {if (user?.role !== "ADMIN") return; let alive = true;
    apiClient<Details>("/workspaces/current").then(value => {if (alive) {setForm(value); setBaseline(JSON.stringify(value)); setError("");}}).catch(e => {if (alive) setError(errorMessage(e));});
    return () => {alive = false;};
  }, [user?.role, retry]);
  if (user?.role !== "ADMIN") return <section><h1 className="text-xl font-semibold">Access restricted</h1><p>Only your company administrator can edit company settings.</p></section>;
  return <section className="max-w-3xl space-y-5"><div><h1 className="text-2xl font-bold">Company settings</h1><p className="mt-2 text-sm text-slate-600">These details appear on future invoices. Previously issued documents retain their snapshots.</p></div>
    {error && <p role="alert" className="rounded bg-red-50 p-4 text-red-700">{error} {!form && <button type="button" onClick={() => setRetry(v => v+1)}>Retry</button>}</p>}
    {message && <p role="status" className="rounded bg-green-50 p-4 text-green-800">{message}</p>}
    {!form ? !error && <p role="status">Loading company…</p> : <form className="space-y-4 rounded-lg border bg-white p-6" onSubmit={async e => {
      e.preventDefault(); setBusy(true); setError(""); setMessage("");
      try {const saved = await apiClient<Details>("/workspaces/current", {method: "PATCH", body: JSON.stringify({name: form.name, issuer: form.issuer, expected_version: form.version})}); setForm(saved); setBaseline(JSON.stringify(saved)); setMessage("Company settings saved."); await refreshUser();} catch (e) {setError(errorMessage(e));} finally {setBusy(false);}
    }}>
      <p className="text-sm">Workspace: <strong>{form.slug}</strong></p><p className="text-sm">Share with your team: <Link className="text-blue-700 underline" href={`/login?workspace=${form.slug}`}>Workspace sign-in</Link> · <Link className="text-blue-700 underline" href={`/register?workspace=${form.slug}`}>Customer registration</Link></p>
      <label className="block text-sm">Company name<input className={inputStyle} required maxLength={255} value={form.name} onChange={e => setForm({...form, name: e.target.value})} /></label>
      <div className="grid gap-4 sm:grid-cols-2">{fields.map(([key,label]) => <label key={key} className="block text-sm">{label}<input className={inputStyle} type={key === "email" ? "email" : "text"} maxLength={key === "postal_code" ? 32 : ["phone","country"].includes(key) ? 64 : ["city","state"].includes(key) ? 128 : 255} value={form.issuer[key] || ""} onChange={e => setForm({...form, issuer: {...form.issuer, [key]: e.target.value}})} /></label>)}</div>
      <button type="submit" className={secondaryStyle} disabled={busy}>{busy ? "Saving…" : "Save company settings"}</button>
    </form>}
  </section>;
}
