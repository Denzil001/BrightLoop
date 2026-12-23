"use client";
import { useEffect, useState } from "react";
import Link from "next/link";
import { useDialogChanges, useUnsavedChanges } from "@/lib/useUnsavedChanges";
import Modal from "@/components/Modal";
import { apiClient } from "@/lib/api";
import { formatCurrency } from "@/lib/utils";
import { inputStyle, secondaryStyle, errorMessage } from "@/lib/subscriptions";

type Rule = {id: string; name: string; version: number; maximum_uses?: number | null};
type History = {total: number; items: {id: string; invoice_id: string; invoice_number: string; revision: number; amount: string; created_at: string}[]};
export default function DiscountManagement({rule, onSaved}: {rule: Rule; onSaved: () => void}) {
  const [open, setOpen] = useState(false);
  const [name, setName] = useState(rule.name);
  const [cap, setCap] = useState(String(rule.maximum_uses ?? ""));
  const [page, setPage] = useState(1);
  const [retry, setRetry] = useState(0);
  const [history, setHistory] = useState<History | null>(null);
  const [loading, setLoading] = useState(false);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  useUnsavedChanges(useDialogChanges(open, {name, cap}));
  useEffect(() => {
    if (!open) return;
    let alive = true;
    setLoading(true); setError(""); setHistory(null);
    apiClient<History>(`/discounts/${rule.id}/redemptions?page=${page}&page_size=10`)
      .then(value => {if (alive) setHistory(value);})
      .catch(e => {if (alive) setError(errorMessage(e));})
      .finally(() => {if (alive) setLoading(false);});
    return () => {alive = false;};
  }, [open, page, rule.id, retry]);
  return <><button type="button" className={secondaryStyle} onClick={() => {
    setName(rule.name); setCap(String(rule.maximum_uses ?? "")); setPage(1); setHistory(null); setOpen(true);
  }}>Manage</button>{open && <Modal busy={saving} onDismiss={() => setOpen(false)} className="flex min-h-full items-center justify-center p-4">
    <div className="w-full max-w-2xl max-h-[90dvh] overflow-y-auto space-y-4 rounded-lg bg-white p-6 text-left">
      <h2 className="text-xl font-semibold">Manage discount: {rule.name}</h2>
      {error && <p role="alert" className="text-red-700">{error} <button type="button" onClick={() => setRetry(v => v + 1)}>Retry history</button></p>}
      <form className="space-y-3" onSubmit={async e => {
        e.preventDefault(); setSaving(true); setError("");
        try {
          await apiClient(`/discounts/${rule.id}`, {method: "PATCH", body: JSON.stringify({name: name.trim(), maximum_uses: cap === "" ? null : Number(cap), expected_version: rule.version})});
          onSaved(); setOpen(false);
        } catch (e) {setError(errorMessage(e));} finally {setSaving(false);}
      }}>
        <label className="block">Rule name<input aria-label="Rule name" required maxLength={255} className={inputStyle} value={name} onChange={e => setName(e.target.value)} /></label>
        <label className="block">Usage cap<input aria-label="Usage cap" type="number" min="1" max="2147483647" step="1" className={inputStyle} value={cap} onChange={e => setCap(e.target.value)} /></label>
        <p className="text-sm">Empty means unlimited. The cap cannot be lower than committed usage. Existing invoices remain unchanged.</p>
        <button type="submit" className={secondaryStyle} disabled={saving}>{saving ? "Saving…" : "Save rule"}</button>
      </form>
      <h3 className="font-semibold">Committed redemptions</h3>
      {loading ? <p role="status">Loading history…</p> : history && <>
        {!history.items.length && <p>No committed redemptions.</p>}
        <ul className="space-y-2">{history.items.map(row => <li key={row.id}><Link className="text-blue-700 underline" href={`/app/invoices/${row.invoice_id}`}>{row.invoice_number}</Link> · Revision {row.revision} · {formatCurrency(row.amount)} · {row.created_at.slice(0, 10)}</li>)}</ul>
        <div className="flex justify-between"><button type="button" disabled={page === 1} onClick={() => setPage(p => p - 1)}>Previous</button><span>{history.total} redemptions · Page {page}</span><button type="button" disabled={page * 10 >= history.total} onClick={() => setPage(p => p + 1)}>Next</button></div>
      </>}
      <button type="button" data-discard-form className={secondaryStyle} onClick={() => setOpen(false)}>Close</button>
    </div>
  </Modal>}</>;
}
