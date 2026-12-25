import { useEffect, useState } from "react";
import { motion } from "framer-motion";
import { t } from "./i18n";
const tg = (window as any).Telegram?.WebApp;
const API = (import.meta as any).env.VITE_API_URL || "http://localhost:8000";
async function api(path: string, method = "GET", body?: object) {
  const r = await fetch(API + path, { method, headers: { "Content-Type": "application/json", "X-Init-Data": tg?.initData ?? "" }, body: body && JSON.stringify(body) });
  const data = await r.json();
  if (!r.ok) throw new Error(typeof data.detail === "string" ? data.detail : "Ma’lumotni tekshiring");
  return data;
}
const LEVELS: [number, string][] = [[101,"Imperator 👑"],[61,"Afsona 🌟"],[31,"Usta 💎"],[19,"Katta 🔥"],[11,"Podrostok ⚡"],[0,"Yosh bola 🐣"]];
const BG: Record<string,string> = { night:"linear-gradient(#050816,#23306b)", snow:"linear-gradient(#5b86b8,#1d2f55)", space:"linear-gradient(135deg,#190b36,#4b1d73)" };

export default function App() {
  const [me, setMe] = useState<any>(null);
  const [tab, setTab] = useState<"fire"|"note"|"play"|"shop"|"top">("fire");
  const [msg, setMsg] = useState("");
  const [text, setText] = useState("");
  const [species, setSpecies] = useState("penguin");
  const [top, setTop] = useState<any[]>([]);
  const load = () => api("/api/me").then(setMe).catch(e => setMsg(e.message));
  const act = async (path: string, body?: object, method = "POST") => {
    try {
      const r = await api(path, method, body);
      setMsg(r.prize ? `Yutuq: ${r.prize}` : "");
      if (r.link) tg.openInvoice(r.link, (s: string) => s === "paid" && setTimeout(load, 1500));
      await load(); return true;
    } catch (e: any) { setMsg(e.message); return false; }
  };
  useEffect(() => { tg?.ready(); tg?.expand(); load(); const i = setInterval(load, 10000); return () => clearInterval(i); }, []);
  useEffect(() => { if (tab === "top") api("/api/top").then(setTop).catch(e => setMsg(e.message)); }, [tab]);
  if (!me) return <p className="p-8 text-center">{msg || "Olov yoqilmoqda…"}</p>;
  const p = me.pair;
  const icon = (id?: string) => me.items.find((i: any) => i.id === id)?.icon;
  const lv = p ? LEVELS.findIndex(l => p.streak >= l[0]) : 5;
  const grow = 5 - lv;

  return <main className="max-w-md mx-auto p-4 pb-24 space-y-3">
    <header className="flex justify-between font-bold"><span>OLOVCHA</span><span>🪙 {me.coins}</span></header>
    {msg && <p role="status" className="glass">{msg}</p>}
    {tab === "fire" && <>
      {p && <section className="glass text-center overflow-hidden" style={{ background: BG[p.bg] }}>
        <div className="relative h-64 grid place-items-center">
          <motion.div className="absolute rounded-full blur-2xl bg-orange-500" style={{ width: 120 + grow*25, height: 120 + grow*25 }} animate={{ opacity: p.streak ? [.35,.7,.35] : .1, scale: [1,1.12,1] }} transition={{ repeat: Infinity, duration: 2.2 - grow*.2 }} />
          <motion.div className="relative" style={{ fontSize: 90 + grow*12 }} animate={{ y: [0,-8,0] }} transition={{ repeat: Infinity, duration: 2 }} whileTap={{ rotate: 12 }}>
            {icon(p.species)}{p.hat && <span className="absolute -top-6 inset-x-0 text-5xl">{icon(p.hat)}</span>}
          </motion.div>
        </div>
        <p className="text-6xl font-black">🔥 {p.streak}</p>
        <p>{p.name}, {LEVELS[lv][1]}. 🧊 {p.freezes}</p>
      </section>}
      {!p && <div className="glass flex gap-2">{["penguin","fox"].map(id => <button key={id} aria-pressed={species===id} onClick={() => setSpecies(id)} className={`flex-1 text-6xl rounded-xl p-3 ${species===id ? "bg-orange-500/40" : ""}`}>{icon(id)}</button>)}</div>}
      <div className="glass flex gap-2">
        <input aria-label="Olovcha nomi" className="flex-1 min-w-0 bg-transparent" placeholder="Olovcha nomi" maxLength={20} value={text} onChange={e => setText(e.target.value)} />
        <button className="btn" disabled={text.trim().length < 2} onClick={async () => await act("/api/pair", { name: text.trim(), species }, "PUT") && setText("")}>{p ? "Nomlash" : "Ochish"}</button>
      </div>
      {p && !p.joined && <button className="btn w-full" onClick={() => tg.openTelegramLink(`https://t.me/share/url?url=${encodeURIComponent(p.invite)}`)}>{t.invite}</button>}
    </>}
    {tab === "note" && <>
      <div className="flex gap-2">
        <input aria-label={t.note} className="glass flex-1 min-w-0" placeholder="Bugun kayfiyating qanday? 😊" value={text} maxLength={500} onChange={e => setText(e.target.value)} />
        <button className="btn" disabled={!text.trim()} onClick={async () => await act("/api/note", { text }) && setText("")}>{t.send}</button>
      </div>
      <div className="flex gap-2 text-3xl">{["😊","🥰","😴","🔥","🫶"].map(x => <button key={x} onClick={() => setText(text + x)}>{x}</button>)}</div>
      {!me.notes.length && <p>Hali zapiska yo‘q. Birinchisini yozing.</p>}
      {me.notes.map((n: any) => <p key={n.id} className={`glass w-fit max-w-[85%] break-words ${n.mine ? "ml-auto" : ""}`}>{n.text}</p>)}
    </>}
    {tab === "play" && <div className="text-center space-y-4">
      <motion.button aria-label="Olovni bos" whileTap={{ scale: .8 }} className="text-9xl" disabled={me.taps >= 100} onClick={() => act("/api/tap")}>🔥</motion.button>
      <p>Energiya: {100 - me.taps}/100</p>
      <button className="btn w-full" disabled={me.spun} onClick={() => act("/api/spin")}>🎡 Omad g‘ildiragi {me.spun && "(ertaga)"}</button>
    </div>}
    {tab === "shop" && <div className="grid grid-cols-2 gap-3">{me.items.map((i: any) => {
      const has = me.owned.includes(i.id);
      return <div key={i.id} className="glass text-center space-y-2">
        <div className="text-5xl">{i.icon}</div><p>{i.name}</p>
        {has ? <button className="btn w-full" onClick={() => act(`/api/shop/${i.id}/equip`)}>Kiyish</button>
          : <><button className="btn w-full" onClick={() => act(`/api/shop/${i.id}/coins`)}>🪙 {i.coins}</button>
             <button className="btn w-full" onClick={() => act(`/api/shop/${i.id}/stars`)}>⭐ {i.stars}</button></>}
      </div>; })}</div>}
    {tab === "top" && (top.length ? top.map((r, i) => <p key={i} className="glass flex justify-between"><span>{i+1}. {r.name}</span><b>🔥 {r.streak}</b></p>) : <p>Reyting hali bo‘sh.</p>)}
    <nav className="fixed bottom-0 inset-x-0 flex bg-[#0b1230] pb-[env(safe-area-inset-bottom)]">
      {(["fire","note","play","shop","top"] as const).map(k => <button key={k} onClick={() => { setTab(k); setText(""); setMsg(""); }} className={`flex-1 py-4 text-sm ${tab===k ? "text-orange-400 font-bold" : ""}`}>{t[k]}</button>)}
    </nav>
  </main>;
}
