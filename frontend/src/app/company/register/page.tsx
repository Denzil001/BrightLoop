"use client";
import { useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Layers } from "lucide-react";
import { apiClient } from "@/lib/api";
import { useAuth } from "@/context/AuthContext";
import { PasswordChecklist } from "@/components/PasswordChecklist";
import { errorMessage, inputStyle } from "@/lib/subscriptions";
import { useUnsavedChanges } from "@/lib/useUnsavedChanges";

export default function CompanyRegistration() {
  const router = useRouter(); const {login} = useAuth();
  const [name, setName] = useState(""); const [slug, setSlug] = useState(""); const [customSlug, setCustomSlug] = useState(false);
  const [admin, setAdmin] = useState(""); const [email, setEmail] = useState("");
  const [password, setPassword] = useState(""); const [confirm, setConfirm] = useState("");
  const [busy, setBusy] = useState(false); const [error, setError] = useState(""); const [created, setCreated] = useState(false);
  useUnsavedChanges(!created && Boolean(name || admin || email || password));
  return <main className="flex min-h-screen items-center justify-center bg-slate-50 px-4 py-10"><div className="w-full max-w-lg rounded-xl border bg-white p-7 shadow-sm sm:p-9">
    <Link href="/" className="mb-7 flex items-center gap-2 font-bold text-blue-700"><Layers aria-hidden="true" />BrightLoop</Link>
    <h1 className="text-2xl font-bold">Create your company workspace</h1><p className="mt-2 text-sm leading-relaxed text-slate-600">You’ll become its administrator. Add staff, configure your plans and start managing customers after sign-in.</p>
    {error && <p role="alert" className="mt-5 rounded-lg bg-red-50 p-3 text-sm text-red-700">{error}</p>}
    {created ? <div className="mt-6 space-y-4"><p role="status">Your company has been created.</p><Link href={`/login?workspace=${encodeURIComponent(slug)}`} className="font-semibold text-blue-700 underline">Sign in to {name}</Link></div> : <form className="mt-6 space-y-4" onSubmit={async event => {
      event.preventDefault(); setError(""); if (password !== confirm) {setError("Passwords do not match."); return;}
      setBusy(true);
      try {
        await apiClient("/workspaces", {method: "POST", body: JSON.stringify({company_name: name, slug, admin_name: admin, email, password})});
        setCreated(true);
        try {await login(email, password, slug); router.push("/app");} catch {setError("Your company is ready. Please sign in using your workspace name and administrator credentials.");}
      } catch (e) {setError(errorMessage(e));} finally {setBusy(false);}
    }}>
      <label className="block text-sm font-medium">Company name<input id="company-name" className={inputStyle} required maxLength={255} autoComplete="organization" value={name} onChange={e => {setName(e.target.value); if (!customSlug) {let value=e.target.value.toLowerCase().replace(/[^a-z0-9]+/g,"-").replace(/^-|-$/g,""); if (value && !/^[a-z]/.test(value)) value=`company-${value}`; setSlug(value.slice(0,48));}}} /></label>
      <label className="block text-sm font-medium">Workspace name<input id="company-slug" className={inputStyle} required minLength={3} maxLength={48} pattern="[a-z][a-z0-9]*(-[a-z0-9]+)*" title="Start with a letter; use lowercase letters, numbers and single hyphens." value={slug} onChange={e => {setCustomSlug(true); setSlug(e.target.value.toLowerCase());}} /><span className="mt-1 block text-xs font-normal text-slate-500">Your team uses this name when signing in, for example acme-services.</span></label>
      <label className="block text-sm font-medium">Your name<input id="admin-name" className={inputStyle} required maxLength={255} autoComplete="name" value={admin} onChange={e => setAdmin(e.target.value)} /></label>
      <label className="block text-sm font-medium">Administrator email<input id="admin-email" className={inputStyle} type="email" required maxLength={255} autoComplete="email" value={email} onChange={e => setEmail(e.target.value)} /></label>
      <label className="block text-sm font-medium">Password<input id="admin-password" className={inputStyle} type="password" required minLength={9} maxLength={128} autoComplete="new-password" value={password} onChange={e => setPassword(e.target.value)} /></label>
      <PasswordChecklist password={password} />
      <label className="block text-sm font-medium">Confirm password<input id="admin-confirm" className={inputStyle} type="password" required autoComplete="new-password" value={confirm} onChange={e => setConfirm(e.target.value)} /></label>
      <button type="submit" disabled={busy} className="w-full rounded-lg bg-blue-700 px-4 py-3 font-semibold text-white hover:bg-blue-800 disabled:opacity-60">{busy ? "Creating your workspace…" : "Create company"}</button>
    </form>}
    <p className="mt-6 text-center text-sm text-slate-600">Already have a workspace? <Link href="/login" className="font-medium text-blue-700 underline">Sign in</Link></p>
  </div></main>;
}
