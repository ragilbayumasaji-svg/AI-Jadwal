'use client';

import { useState, useEffect, useCallback } from 'react';
import { apiFetch, getToken, setToken, clearToken, API_BASE } from '../lib/api';

const VAPID_PUBLIC_KEY = process.env.NEXT_PUBLIC_VAPID_PUBLIC_KEY || '';

type ViewState = 'loading' | 'login' | 'register' | 'onboarding' | 'chat';

interface UserProfile {
  id: string;
  name: string;
  email: string;
  face_shape: string | null;
  skin_tone: string | null;
  height_cm: number | null;
  weight_kg: number | null;
  profile_complete: boolean;
}

interface Outfit {
  haircut: string;
  top: string;
  bottom: string;
  shoes: string;
  accessories: string;
}

interface References {
  pinterest: string;
  tiktok: string;
  instagram: string;
}

interface AgendaPayload {
  id: string;
  event: string;
  datetime: string;
  outfit_summary: string;
}

interface Message {
  role: 'user' | 'assistant';
  content: string;
  outfit?: Outfit;
  references?: References;
  agenda?: AgendaPayload;
}

interface Agenda {
  id: string;
  event_name: string;
  event_type: string;
  event_datetime: string;
  recommended_outfit: string;
  is_notified: number;
}

const FACE_SHAPES = ['oval', 'square', 'round', 'oblong', 'diamond', 'heart'];
const SKIN_TONES = ['warm', 'cool', 'neutral'];

function urlBase64ToUint8Array(base64String: string) {
  const padding = '='.repeat((4 - (base64String.length % 4)) % 4);
  const base64 = (base64String + padding).replace(/-/g, '+').replace(/_/g, '/');
  const rawData = atob(base64);
  return Uint8Array.from([...rawData].map((c) => c.charCodeAt(0)));
}

export default function Home() {
  const [view, setView] = useState<ViewState>('loading');
  const [user, setUser] = useState<UserProfile | null>(null);
  const [authError, setAuthError] = useState('');
  const [sidebarOpen, setSidebarOpen] = useState(false);

  // auth form fields
  const [formName, setFormName] = useState('');
  const [formEmail, setFormEmail] = useState('');
  const [formPassword, setFormPassword] = useState('');
  const [authLoading, setAuthLoading] = useState(false);

  // onboarding fields
  const [obFaceShape, setObFaceShape] = useState('oval');
  const [obSkinTone, setObSkinTone] = useState('warm');
  const [obHeight, setObHeight] = useState('170');
  const [obWeight, setObWeight] = useState('60');
  const [obError, setObError] = useState('');
  const [obLoading, setObLoading] = useState(false);
  const [editingProfile, setEditingProfile] = useState(false);

  // chat state
  const [inputMessage, setInputMessage] = useState('');
  const [messages, setMessages] = useState<Message[]>([]);
  const [loading, setLoading] = useState(false);
  const [agendas, setAgendas] = useState<Agenda[]>([]);
  const [notifStatus, setNotifStatus] = useState<'idle' | 'granted' | 'denied' | 'unsupported'>('idle');

  // ---------- Bootstrap: cek token yang tersimpan ----------
  useEffect(() => {
    const token = getToken();
    if (!token) {
      setView('login');
      return;
    }
    (async () => {
      try {
        const res = await apiFetch('/profile');
        if (!res.ok) {
          clearToken();
          setView('login');
          return;
        }
        const data: UserProfile = await res.json();
        setUser(data);
        if (data.profile_complete) {
          setMessages([{ role: 'assistant', content: `Halo ${data.name}, ada rekomendasi outfit yang bisa Butler bantu hari ini? Kalau ada acara, sebutkan juga jamnya (misal: "besok jam 7 malam first date"), nanti Butler ingetin otomatis.` }]);
          setView('chat');
        } else {
          setView('onboarding');
        }
      } catch {
        setView('login');
      }
    })();
  }, []);

  const fetchAgendas = useCallback(async () => {
    try {
      const res = await apiFetch('/agendas');
      const data = await res.json();
      setAgendas(Array.isArray(data) ? data : []);
    } catch {
      setAgendas([]);
    }
  }, []);

  useEffect(() => {
    if (view === 'chat') fetchAgendas();
  }, [view, fetchAgendas]);

  // ---------- Push notification setup ----------
  const setupPush = useCallback(async () => {
    if (!('serviceWorker' in navigator) || !('PushManager' in window)) {
      setNotifStatus('unsupported');
      return;
    }
    try {
      const reg = await navigator.serviceWorker.register('/sw.js');
      const permission = await Notification.requestPermission();
      if (permission !== 'granted') {
        setNotifStatus('denied');
        return;
      }
      setNotifStatus('granted');
      if (!VAPID_PUBLIC_KEY) return;

      let sub = await reg.pushManager.getSubscription();
      if (!sub) {
        sub = await reg.pushManager.subscribe({
          userVisibleOnly: true,
          applicationServerKey: urlBase64ToUint8Array(VAPID_PUBLIC_KEY),
        });
      }
      const subJson = sub.toJSON();
      await apiFetch('/subscribe', {
        method: 'POST',
        body: JSON.stringify({ endpoint: subJson.endpoint, keys: subJson.keys }),
      });
    } catch (err) {
      console.error('Push setup gagal:', err);
    }
  }, []);

  useEffect(() => {
    if (view === 'chat') setupPush();
  }, [view, setupPush]);

  // ---------- Auth actions ----------
  const handleLogin = async () => {
    setAuthError('');
    setAuthLoading(true);
    try {
      const res = await fetch(`${API_BASE}/auth/login`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email: formEmail, password: formPassword }),
      });
      const data = await res.json();
      if (!res.ok) {
        setAuthError(data.detail || 'Gagal login');
        return;
      }
      setToken(data.token);
      setUser(data.user);
      if (data.user.profile_complete) {
        setMessages([{ role: 'assistant', content: `Selamat datang kembali, ${data.user.name}!` }]);
        setView('chat');
      } else {
        setView('onboarding');
      }
    } catch {
      setAuthError(`Gagal terhubung ke server (${API_BASE}).`);
    } finally {
      setAuthLoading(false);
    }
  };

  const handleRegister = async () => {
    setAuthError('');
    setAuthLoading(true);
    try {
      const res = await fetch(`${API_BASE}/auth/register`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ name: formName, email: formEmail, password: formPassword }),
      });
      const data = await res.json();
      if (!res.ok) {
        setAuthError(data.detail || (Array.isArray(data) ? data[0]?.msg : 'Gagal daftar'));
        return;
      }
      setToken(data.token);
      setUser(data.user);
      setView('onboarding');
    } catch {
      setAuthError(`Gagal terhubung ke server (${API_BASE}).`);
    } finally {
      setAuthLoading(false);
    }
  };

  const handleLogout = () => {
    clearToken();
    setUser(null);
    setMessages([]);
    setAgendas([]);
    setView('login');
  };

  const handleDeleteAccount = async () => {
    if (!confirm('Yakin hapus akun? Semua data (profil, agenda, riwayat) akan dihapus permanen dan tidak bisa dikembalikan.')) return;
    await apiFetch('/profile', { method: 'DELETE' });
    handleLogout();
  };

  // ---------- Onboarding ----------
  const handleSaveProfile = async () => {
    setObError('');
    const height = parseInt(obHeight, 10);
    const weight = parseInt(obWeight, 10);
    if (!height || !weight) {
      setObError('Tinggi dan berat badan harus diisi angka.');
      return;
    }
    setObLoading(true);
    try {
      const res = await apiFetch('/profile', {
        method: 'PUT',
        body: JSON.stringify({
          face_shape: obFaceShape,
          skin_tone: obSkinTone,
          height_cm: height,
          weight_kg: weight,
        }),
      });
      const data = await res.json();
      if (!res.ok) {
        setObError(data.detail || 'Gagal simpan profil');
        return;
      }
      setUser(data);
      setEditingProfile(false);
      setMessages((prev) => prev.length ? prev : [{ role: 'assistant', content: `Siap ${data.name}, profil kamu sudah tersimpan. Sekarang coba tanya rekomendasi outfit!` }]);
      setView('chat');
    } catch {
      setObError(`Gagal terhubung ke server (${API_BASE}).`);
    } finally {
      setObLoading(false);
    }
  };

  const openEditProfile = () => {
    if (user) {
      setObFaceShape(user.face_shape || 'oval');
      setObSkinTone(user.skin_tone || 'warm');
      setObHeight(String(user.height_cm || 170));
      setObWeight(String(user.weight_kg || 60));
    }
    setEditingProfile(true);
    setView('onboarding');
    setSidebarOpen(false);
  };

  // ---------- Chat ----------
  const sendMessage = async () => {
    const text = inputMessage.trim();
    if (!text || loading) return;

    setInputMessage('');
    setMessages((prev) => [...prev, { role: 'user', content: text }]);
    setLoading(true);

    try {
      const res = await apiFetch('/chat', {
        method: 'POST',
        body: JSON.stringify({ message: text }),
      });
      if (res.status === 401) {
        handleLogout();
        return;
      }
      if (!res.ok) throw new Error(`Backend error ${res.status}`);
      const data = await res.json();

      setMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          content: data.reply || 'Tidak ada respon dari backend.',
          outfit: data.outfit || undefined,
          references: data.references || undefined,
          agenda: data.agenda || undefined,
        },
      ]);
      if (data.agenda) fetchAgendas();
    } catch {
      setMessages((prev) => [...prev, { role: 'assistant', content: `Gagal terhubung ke Backend (${API_BASE}). Pastikan server backend nyala.` }]);
    } finally {
      setLoading(false);
    }
  };

  const formatCountdown = (iso: string) => {
    const target = new Date(iso.replace(' ', 'T'));
    const diffMs = target.getTime() - Date.now();
    if (diffMs <= 0) return 'Sudah lewat';
    const hrs = Math.floor(diffMs / 3_600_000);
    const mins = Math.floor((diffMs % 3_600_000) / 60_000);
    if (hrs >= 24) return `${Math.floor(hrs / 24)} hari lagi`;
    if (hrs > 0) return `${hrs}j ${mins}m lagi`;
    return `${mins}m lagi`;
  };

  // ================= RENDER =================

  if (view === 'loading') {
    return (
      <div className="flex h-screen items-center justify-center bg-neutral-900 text-neutral-400 text-sm">
        Memuat...
      </div>
    );
  }

  if (view === 'login' || view === 'register') {
    const isLogin = view === 'login';
    return (
      <div className="flex h-screen items-center justify-center bg-neutral-900 text-white px-4">
        <div className="w-full max-w-sm bg-neutral-950 border border-neutral-800 rounded-2xl p-6">
          <h1 className="text-2xl font-bold text-amber-500 mb-1">FitStyle Butler</h1>
          <p className="text-xs text-neutral-400 mb-6">{isLogin ? 'Masuk ke akun kamu' : 'Bikin akun baru'}</p>

          {!isLogin && (
            <input
              type="text"
              placeholder="Nama"
              value={formName}
              onChange={(e) => setFormName(e.target.value)}
              className="w-full mb-3 bg-neutral-800 border border-neutral-700 rounded-lg px-4 py-3 text-sm focus:outline-none focus:border-amber-500"
            />
          )}
          <input
            type="email"
            placeholder="Email"
            value={formEmail}
            onChange={(e) => setFormEmail(e.target.value)}
            className="w-full mb-3 bg-neutral-800 border border-neutral-700 rounded-lg px-4 py-3 text-sm focus:outline-none focus:border-amber-500"
          />
          <input
            type="password"
            placeholder="Password (min. 6 karakter)"
            value={formPassword}
            onChange={(e) => setFormPassword(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && (isLogin ? handleLogin() : handleRegister())}
            className="w-full mb-4 bg-neutral-800 border border-neutral-700 rounded-lg px-4 py-3 text-sm focus:outline-none focus:border-amber-500"
          />

          {authError && <p className="text-xs text-red-400 mb-3">{authError}</p>}

          <button
            onClick={isLogin ? handleLogin : handleRegister}
            disabled={authLoading}
            className="w-full bg-amber-600 hover:bg-amber-500 font-semibold py-3 rounded-lg text-sm transition disabled:opacity-50"
          >
            {authLoading ? 'Memproses...' : isLogin ? 'Masuk' : 'Daftar'}
          </button>

          <p className="text-xs text-neutral-500 mt-4 text-center">
            {isLogin ? 'Belum punya akun? ' : 'Sudah punya akun? '}
            <button
              onClick={() => { setAuthError(''); setView(isLogin ? 'register' : 'login'); }}
              className="text-amber-500 hover:underline"
            >
              {isLogin ? 'Daftar di sini' : 'Masuk di sini'}
            </button>
          </p>
          <p className="text-[10px] text-neutral-600 mt-4 text-center">
            Password kamu disimpan terenkripsi (hashed) dan tidak pernah dibagikan.
          </p>
        </div>
      </div>
    );
  }

  if (view === 'onboarding') {
    return (
      <div className="flex h-screen items-center justify-center bg-neutral-900 text-white px-4">
        <div className="w-full max-w-md bg-neutral-950 border border-neutral-800 rounded-2xl p-6">
          <h1 className="text-xl font-bold text-amber-500 mb-1">{editingProfile ? 'Edit Profil' : 'Lengkapi Profil Kamu'}</h1>
          <p className="text-xs text-neutral-400 mb-6">Data ini dipakai buat menyesuaikan rekomendasi outfit — cuma kamu yang bisa lihat.</p>

          <label className="text-xs text-neutral-400 mb-1 block">Bentuk Wajah</label>
          <select value={obFaceShape} onChange={(e) => setObFaceShape(e.target.value)}
            className="w-full mb-4 bg-neutral-800 border border-neutral-700 rounded-lg px-4 py-3 text-sm focus:outline-none focus:border-amber-500">
            {FACE_SHAPES.map((f) => <option key={f} value={f}>{f}</option>)}
          </select>

          <label className="text-xs text-neutral-400 mb-1 block">Warna Kulit</label>
          <select value={obSkinTone} onChange={(e) => setObSkinTone(e.target.value)}
            className="w-full mb-4 bg-neutral-800 border border-neutral-700 rounded-lg px-4 py-3 text-sm focus:outline-none focus:border-amber-500">
            {SKIN_TONES.map((s) => <option key={s} value={s}>{s}</option>)}
          </select>

          <div className="flex gap-3 mb-4">
            <div className="flex-1">
              <label className="text-xs text-neutral-400 mb-1 block">Tinggi (cm)</label>
              <input type="number" value={obHeight} onChange={(e) => setObHeight(e.target.value)}
                className="w-full bg-neutral-800 border border-neutral-700 rounded-lg px-4 py-3 text-sm focus:outline-none focus:border-amber-500" />
            </div>
            <div className="flex-1">
              <label className="text-xs text-neutral-400 mb-1 block">Berat (kg)</label>
              <input type="number" value={obWeight} onChange={(e) => setObWeight(e.target.value)}
                className="w-full bg-neutral-800 border border-neutral-700 rounded-lg px-4 py-3 text-sm focus:outline-none focus:border-amber-500" />
            </div>
          </div>

          {obError && <p className="text-xs text-red-400 mb-3">{obError}</p>}

          <div className="flex gap-2">
            {editingProfile && (
              <button onClick={() => { setEditingProfile(false); setView('chat'); }}
                className="flex-1 bg-neutral-800 hover:bg-neutral-700 font-semibold py-3 rounded-lg text-sm transition">
                Batal
              </button>
            )}
            <button onClick={handleSaveProfile} disabled={obLoading}
              className="flex-1 bg-amber-600 hover:bg-amber-500 font-semibold py-3 rounded-lg text-sm transition disabled:opacity-50">
              {obLoading ? 'Menyimpan...' : 'Simpan'}
            </button>
          </div>
        </div>
      </div>
    );
  }

  // ---------- Chat view ----------
  return (
    <div className="flex h-screen bg-neutral-900 text-white font-sans overflow-hidden relative">
      {/* Mobile overlay */}
      {sidebarOpen && (
        <div className="fixed inset-0 bg-black/60 z-20 md:hidden" onClick={() => setSidebarOpen(false)} />
      )}

      {/* Sidebar */}
      <div className={`fixed md:relative inset-y-0 left-0 w-72 bg-neutral-950 p-4 border-r border-neutral-800 flex flex-col z-30 overflow-y-auto transform transition-transform duration-200 ${sidebarOpen ? 'translate-x-0' : '-translate-x-full'} md:translate-x-0`}>
        <div className="flex items-center justify-between mb-1">
          <h1 className="text-xl font-bold text-amber-500">FitStyle Butler</h1>
          <button className="md:hidden text-neutral-400" onClick={() => setSidebarOpen(false)}>✕</button>
        </div>

        <div className="bg-neutral-800 border border-neutral-700 rounded-lg p-3 mb-4 mt-3">
          <div className="font-semibold text-sm">{user?.name}</div>
          <div className="text-xs text-neutral-400">{user?.email}</div>
          <div className="text-xs text-neutral-500 mt-1">{user?.face_shape} · {user?.skin_tone} · {user?.height_cm}cm/{user?.weight_kg}kg</div>
          <div className="flex gap-2 mt-2">
            <button onClick={openEditProfile} className="text-[11px] px-2 py-1 rounded bg-neutral-700 hover:bg-neutral-600">Edit Profil</button>
            <button onClick={handleLogout} className="text-[11px] px-2 py-1 rounded bg-neutral-700 hover:bg-neutral-600">Logout</button>
          </div>
        </div>

        <div className="text-xs text-neutral-500 mb-4">
          🔔 Notifikasi:{' '}
          {notifStatus === 'granted' && <span className="text-emerald-400">Aktif</span>}
          {notifStatus === 'denied' && <span className="text-red-400">Ditolak user</span>}
          {notifStatus === 'unsupported' && <span className="text-neutral-500">Butuh HTTPS (belum aktif)</span>}
          {notifStatus === 'idle' && <span className="text-neutral-500">Menunggu izin...</span>}
        </div>

        <p className="text-xs text-neutral-400 mb-2">AGENDA MENDATANG:</p>
        <div className="space-y-2 flex-1">
          {agendas.length === 0 && <p className="text-xs text-neutral-600 italic">Belum ada agenda tersimpan.</p>}
          {agendas.map((a) => (
            <div key={a.id} className="bg-neutral-800 border border-neutral-700 rounded-lg p-3 text-xs">
              <div className="font-semibold text-amber-400">{a.event_name}</div>
              <div className="text-neutral-400 mt-0.5">{a.event_datetime}</div>
              <div className="text-neutral-500 mt-1">{a.recommended_outfit}</div>
              <div className="text-emerald-400 mt-1">{formatCountdown(a.event_datetime)}</div>
            </div>
          ))}
        </div>

        <button onClick={handleDeleteAccount} className="text-[11px] text-red-500 hover:text-red-400 mt-4 text-left">
          Hapus Akun Permanen
        </button>
      </div>

      {/* Main Chat Area */}
      <div className="flex-1 flex flex-col justify-between p-4 md:p-6 w-full">
        <div className="flex items-center gap-2 mb-2 md:hidden">
          <button onClick={() => setSidebarOpen(true)} className="text-amber-500 text-xl px-2">☰</button>
          <span className="text-sm text-neutral-400">FitStyle Butler</span>
        </div>

        <div className="overflow-y-auto space-y-4 pr-1 md:pr-2 flex-1 mb-4">
          {messages.map((m, idx) => (
            <div key={idx} className={`flex flex-col ${m.role === 'user' ? 'items-end' : 'items-start'}`}>
              <div className={`p-4 rounded-xl max-w-full sm:max-w-2xl text-sm leading-relaxed ${m.role === 'user' ? 'bg-amber-600 text-white' : 'bg-neutral-800 text-neutral-200 border border-neutral-700'}`}>
                {m.content}
              </div>

              {m.outfit && (
                <div className="mt-2 grid grid-cols-2 sm:grid-cols-3 gap-2 max-w-full sm:max-w-2xl w-full">
                  {Object.entries({
                    Haircut: m.outfit.haircut,
                    Top: m.outfit.top,
                    Bottom: m.outfit.bottom,
                    Sepatu: m.outfit.shoes,
                    Aksesori: m.outfit.accessories,
                  }).map(([label, value]) => (
                    <div key={label} className="bg-neutral-800 border border-neutral-700 rounded-lg p-3">
                      <div className="text-[10px] uppercase tracking-wide text-amber-500 mb-1">{label}</div>
                      <div className="text-xs text-neutral-300">{value}</div>
                    </div>
                  ))}
                </div>
              )}

              {m.references && (
                <div className="mt-2 flex gap-2 flex-wrap">
                  <a href={m.references.pinterest} target="_blank" rel="noreferrer" className="text-xs px-3 py-1.5 rounded-full border border-amber-600 text-amber-400 hover:bg-amber-600 hover:text-white transition">Pinterest ↗</a>
                  <a href={m.references.tiktok} target="_blank" rel="noreferrer" className="text-xs px-3 py-1.5 rounded-full border border-amber-600 text-amber-400 hover:bg-amber-600 hover:text-white transition">TikTok ↗</a>
                  <a href={m.references.instagram} target="_blank" rel="noreferrer" className="text-xs px-3 py-1.5 rounded-full border border-amber-600 text-amber-400 hover:bg-amber-600 hover:text-white transition">Instagram ↗</a>
                </div>
              )}

              {m.agenda && (
                <div className="mt-2 text-xs px-3 py-2 rounded-lg bg-emerald-900/40 border border-emerald-700 text-emerald-300 max-w-full sm:max-w-2xl">
                  ✅ Diingatkan: <strong>{m.agenda.event}</strong> — {m.agenda.datetime}
                </div>
              )}
            </div>
          ))}
          {loading && <div className="text-xs text-neutral-500 animate-pulse">Butler sedang memproses...</div>}
        </div>

        <div className="flex gap-2">
          <input
            type="text"
            value={inputMessage}
            onChange={(e) => setInputMessage(e.target.value)}
            onKeyDown={(e) => e.key === 'Enter' && sendMessage()}
            placeholder='Tanya rekomendasi style... (contoh: "besok jam 7 malam first date")'
            className="flex-1 bg-neutral-800 border border-neutral-700 rounded-lg px-4 py-3 text-sm focus:outline-none focus:border-amber-500 text-white min-w-0"
          />
          <button
            type="button"
            onClick={sendMessage}
            disabled={loading}
            className="bg-amber-600 hover:bg-amber-500 font-semibold px-4 md:px-6 py-3 rounded-lg text-sm transition cursor-pointer disabled:opacity-50 shrink-0"
          >
            Kirim
          </button>
        </div>
      </div>
    </div>
  );
}
