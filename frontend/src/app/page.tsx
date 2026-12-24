"use client";
import Link from "next/link";
import { ArrowRight, Building2, Layers, Receipt, ShieldCheck, Users } from "lucide-react";
import { useAuth } from "@/context/AuthContext";
const features = [
  {icon: Users, title: "A place for every role", text: "Admins manage setup, staff handle operations, and customers see their own records."},
  {icon: Receipt, title: "A clear financial trail", text: "Quotations, invoices, payments and receipts stay connected to your customers."},
  {icon: ShieldCheck, title: "Company-scoped records", text: "Each workspace keeps its team, catalog and financial data separate."},
];
export default function HomePage() {
  const {user} = useAuth();
  return <div className="min-h-screen bg-slate-50 text-slate-900">
    <header className="border-b bg-white"><nav aria-label="Main navigation" className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-4 px-6 py-5">
      <Link href="/" className="flex items-center gap-2 text-xl font-bold text-blue-700"><Layers aria-hidden="true" />BrightLoop</Link>
      <div className="flex items-center gap-5 text-sm font-medium"><Link href="/login">Sign in</Link><Link href="/company/register" className="rounded-lg bg-blue-700 px-4 py-2.5 text-white hover:bg-blue-800">Create company</Link></div>
    </nav></header>
    <main><section className="mx-auto grid max-w-6xl gap-12 px-6 py-16 lg:grid-cols-2 lg:items-center lg:py-24">
      <div><p className="mb-5 text-sm font-semibold uppercase tracking-widest text-blue-700">A workspace for your subscription business</p>
        <h1 className="text-4xl font-bold leading-tight tracking-tight sm:text-5xl">Your company.<br />Your team.<br /><span className="text-blue-700">Subscriptions in order.</span></h1>
        <p className="mt-6 max-w-lg text-lg leading-relaxed text-slate-600">Create your company workspace, add your staff, and manage customer subscriptions from the first quotation to the final payment.</p>
        <div className="mt-8 flex flex-wrap gap-3"><Link href="/company/register" className="inline-flex items-center gap-2 rounded-lg bg-blue-700 px-5 py-3 font-semibold text-white hover:bg-blue-800">Create your company<ArrowRight size={18} aria-hidden="true" /></Link><Link href="/login" className="rounded-lg border border-slate-300 bg-white px-5 py-3 font-semibold hover:bg-slate-100">Sign in to a workspace</Link></div>
        <p className="mt-4 text-sm text-slate-600">Your administrator account is created with your workspace.</p>
        {user && <Link href={user.role === "CUSTOMER" ? "/portal" : "/app"} className="mt-6 inline-block font-semibold text-blue-700 underline">Open {user.workspace?.name || "your workspace"}</Link>}
      </div>
      <div className="rounded-2xl border border-slate-200 bg-white p-7 shadow-sm sm:p-9">
        <div className="mb-6 flex items-center gap-3"><Building2 className="text-blue-700" aria-hidden="true" /><div><h2 className="text-xl font-semibold">A connected workflow.</h2><p className="mt-1 text-sm text-slate-600">Built around the way your team works.</p></div></div>
        <ol className="space-y-5">{[["01", "Set up your catalog", "Define products, recurring plans, taxes and discounts."], ["02", "Bring your team together", "Add staff and give customers their own portal."], ["03", "Keep billing moving", "Prepare quotations, generate invoices and record payments."]].map(([number,title,text]) => <li key={number} className="flex gap-4 border-t border-slate-100 pt-5"><span className="font-mono text-sm font-semibold text-blue-700">{number}</span><div><h3 className="font-semibold">{title}</h3><p className="mt-1 text-sm leading-relaxed text-slate-600">{text}</p></div></li>)}</ol>
      </div>
    </section><section aria-label="Workspace features" className="border-y bg-white"><div className="mx-auto grid max-w-6xl gap-8 px-6 py-12 md:grid-cols-3">{features.map(({icon: Icon,title,text}) => <div key={title}><Icon className="mb-4 text-blue-700" aria-hidden="true" /><h2 className="font-semibold">{title}</h2><p className="mt-2 text-sm leading-relaxed text-slate-600">{text}</p></div>)}</div></section></main>
    <footer className="mx-auto flex max-w-6xl flex-wrap justify-between gap-3 px-6 py-7 text-sm text-slate-600"><span>BrightLoop · Subscription management</span><Link href="/login" className="text-blue-700 underline">Already a customer? Sign in to your company portal</Link></footer>
  </div>;
}
