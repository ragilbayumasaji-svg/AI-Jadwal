"use client";

import { useState, useRef, useEffect } from "react";
import { QRCodeSVG } from "qrcode.react";
import { GoogleOAuthProvider, useGoogleLogin, googleLogout } from "@react-oauth/google";

const GOOGLE_CLIENT_ID = "643174234654-bok6evd1hvldsgdost678ddapqlj4egr.apps.googleusercontent.com";

// Component Tombol Custom Google Login
function CustomGoogleButton({ onSuccess }: { onSuccess: (userInfo: any) => void }) {
  const login = useGoogleLogin({
    onSuccess: async (tokenResponse) => {
      try {
        const res = await fetch("https://www.googleapis.com/oauth2/v3/userinfo", {
          headers: { Authorization: `Bearer ${tokenResponse.access_token}` },
        });
        const userInfo = await res.json();
        onSuccess(userInfo);
      } catch (err) {
        console.error("Failed to fetch user profile", err);
      }
    },
    onError: (error) => console.log("Login Failed:", error),
  });

  return (
    <button
      onClick={() => login()}
      className="flex items-center gap-2 bg-[#222228] hover:bg-[#2a2a32] text-amber-400 border border-amber-500/30 hover:border-amber-400 font-semibold px-4 py-2 rounded-full text-xs transition-all shadow-md active:scale-95"
    >
      <svg className="w-4 h-4" viewBox="0 0 24 24">
        <path
          fill="#EA4335"
          d="M12 5c1.6 0 3 .6 4.1 1.6l3.1-3.1C17.3 1.7 14.8 1 12 1 7.5 1 3.7 3.6 1.9 7.3l3.7 2.9C6.5 7.1 9 5 12 5z"
        />
        <path
          fill="#4285F4"
          d="M23.5 12.3c0-.8-.1-1.6-.2-2.3H12v4.5h6.5c-.3 1.5-1.1 2.8-2.4 3.7l3.7 2.9c2.2-2 3.7-5 3.7-8.8z"
        />
        <path
          fill="#FBBC05"
          d="M5.6 14.8c-.2-.7-.4-1.5-.4-2.3s.2-1.6.4-2.3L1.9 7.3C.7 9.7 0 10.8 0 12.5s.7 2.8 1.9 5.2l3.7-2.9z"
        />
        <path
          fill="#34A853"
          d="M12 23c3.2 0 6-1.1 8-3l-3.7-2.9c-1.1.7-2.5 1.2-4.3 1.2-3 0-5.5-2.1-6.4-5.2L1.9 16C3.7 19.7 7.5 23 12 23z"
        />
      </svg>
      <span>Masuk</span>
    </button>
  );
}

function ButlerApp() {
  const [user, setUser] = useState<any>(null);
  const [messages, setMessages] = useState<any[]>([]);
  const [reminders, setReminders] = useState<any[]>([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [showQR, setShowQR] = useState(false);
  const [mobileUrl, setMobileUrl] = useState("");
  const [backendUrl, setBackendUrl] = useState("");
  const [triggeredAlarms, setTriggeredAlarms] = useState<string[]>([]);
  
  const [selectedPresetSound, setSelectedPresetSound] = useState<string>("beep");
  const [alarmDuration, setAlarmDuration] = useState<number>(5);
  const [useTTS, setUseTTS] = useState<boolean>(true);
  const [activeAlarm, setActiveAlarm] = useState<any | null>(null);

  const chatEndRef = useRef<HTMLDivElement>(null);
  const audioTimeoutRef = useRef<NodeJS.Timeout | null>(null);

  const quickChips = [
    "🍔 Ingetin makan jam 12:00",
    "💧 Ingetin minum air jam 14:00",
    "🏋️ Ingetin olahraga jam 16:30",
    "💊 Ingetin minum obat jam 20:00"
  ];

  useEffect(() => {
    const savedUser = localStorage.getItem("fitstyle_user");
    if (savedUser) {
      setUser(JSON.parse(savedUser));
    }

    const host = window.location.hostname;
    const origin = window.location.origin;
    setBackendUrl(`http://${host}:8000`);
    setMobileUrl(origin);

    if (typeof window !== "undefined" && "Notification" in window) {
      Notification.requestPermission();
    }
  }, []);

  const userEmail = user?.email || "guest@fitstyle.local";

  useEffect(() => {
    if (!backendUrl) return;
    const fetchReminders = async () => {
      try {
        const res = await fetch(`${backendUrl}/reminders/${userEmail}`);
        if (res.ok) {
          const data = await res.json();
          setReminders(data.reminders || []);
        }
      } catch (err) {
        console.error("Sync error:", err);
      }
    };

    fetchReminders();
    const interval = setInterval(fetchReminders, 2000);
    return () => clearInterval(interval);
  }, [userEmail, backendUrl]);

  const handleLoginSuccess = (userInfo: any) => {
    setUser(userInfo);
    localStorage.setItem("fitstyle_user", JSON.stringify(userInfo));
  };

  const handleLogout = () => {
    googleLogout();
    setUser(null);
    localStorage.removeItem("fitstyle_user");
  };

  const speakText = (text: string) => {
    if (typeof window !== "undefined" && "speechSynthesis" in window && useTTS) {
      window.speechSynthesis.cancel();
      const utterance = new SpeechSynthesisUtterance(text);
      utterance.lang = "id-ID";
      utterance.rate = 0.9;
      window.speechSynthesis.speak(utterance);
    }
  };

  const playPresetSound = (type: string, duration: number) => {
    try {
      const ctx = new (window.AudioContext || (window as any).webkitAudioContext)();
      const osc = ctx.createOscillator();
      const gain = ctx.createGain();

      if (type === "bell") {
        osc.type = "triangle";
        osc.frequency.setValueAtTime(523.25, ctx.currentTime);
        gain.gain.setValueAtTime(0.7, ctx.currentTime);
      } else if (type === "chime") {
        osc.type = "sine";
        osc.frequency.setValueAtTime(1046.50, ctx.currentTime);
        gain.gain.setValueAtTime(0.5, ctx.currentTime);
      } else {
        osc.type = "square";
        osc.frequency.setValueAtTime(880, ctx.currentTime);
        gain.gain.setValueAtTime(0.4, ctx.currentTime);
      }

      osc.connect(gain);
      gain.connect(ctx.destination);
      osc.start();
      osc.stop(ctx.currentTime + duration);
    } catch (e) {
      console.error(e);
    }
  };

  const stopAlarmSound = () => {
    if (audioTimeoutRef.current) clearTimeout(audioTimeoutRef.current);
    if (typeof window !== "undefined" && "speechSynthesis" in window) {
      window.speechSynthesis.cancel();
    }
    setActiveAlarm(null);
  };

  const triggerAlarmAlert = (remData?: any) => {
    stopAlarmSound();
    if (typeof window !== "undefined" && "vibrate" in navigator) {
      navigator.vibrate([500, 250, 500, 250, 500]);
    }

    playPresetSound(selectedPresetSound, alarmDuration);
    audioTimeoutRef.current = setTimeout(() => setActiveAlarm(null), alarmDuration * 1000);

    if (remData) {
      setActiveAlarm(remData);
      if (useTTS) speakText(`Bos! Waktunya ${remData.activity}`);
    } else {
      setActiveAlarm({ time_str: "TEST", activity: "Uji Coba Alarm FitStyle Butler!" });
      if (useTTS) speakText("Uji coba suara alarm berhasil, bos!");
    }
  };

  useEffect(() => {
    if (reminders.length === 0) return;
    const checkAlarm = () => {
      const now = new Date();
      const currentHours = String(now.getHours()).padStart(2, "0");
      const currentMinutes = String(now.getMinutes()).padStart(2, "0");
      const currentTimeStr = `${currentHours}:${currentMinutes}`;

      reminders.forEach((rem) => {
        if (rem.time_str === currentTimeStr && !triggeredAlarms.includes(rem.id)) {
          triggerAlarmAlert(rem);
          if (typeof window !== "undefined" && Notification.permission === "granted") {
            new Notification("⏰ FitStyle Butler - Waktunya!", {
              body: `Bos! Waktunya: ${rem.activity}`,
            });
          }
          setTriggeredAlarms((prev) => [...prev, rem.id]);
        }
      });
    };

    const alarmInterval = setInterval(checkAlarm, 2000);
    return () => clearInterval(alarmInterval);
  }, [reminders, triggeredAlarms, alarmDuration, selectedPresetSound, useTTS]);

  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages]);

  const sendMessage = async (textToSend?: string) => {
    const msgText = textToSend || input;
    if (!msgText.trim() || !backendUrl) return;

    setMessages((prev) => [...prev, { role: "user", text: msgText }]);
    if (!textToSend) setInput("");
    setLoading(true);

    try {
      const res = await fetch(`${backendUrl}/chat`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: msgText, user_email: userEmail }),
      });

      if (!res.ok) throw new Error("Backend error");
      const data = await res.json();
      setMessages((prev) => [...prev, { role: "assistant", data, query: msgText }]);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  return (
    <main className="min-h-screen bg-[#0f0f11] text-white p-3 sm:p-6 font-sans relative overflow-x-hidden">
      
      {activeAlarm && (
        <div className="fixed inset-0 bg-black/80 backdrop-blur-md z-50 flex items-center justify-center p-4">
          <div className="bg-[#1a1a1e] border-2 border-amber-500/80 rounded-3xl p-6 max-w-sm w-full text-center shadow-[0_0_50px_rgba(245,158,11,0.3)] space-y-5 animate-bounce">
            <div className="w-16 h-16 bg-amber-500/20 text-amber-400 rounded-full flex items-center justify-center mx-auto text-3xl animate-pulse border border-amber-500/40">
              ⏰
            </div>
            <div>
              <span className="text-[10px] font-bold uppercase tracking-widest text-amber-500 bg-amber-500/10 px-3 py-1 rounded-full border border-amber-500/20">
                PENGINGAT BUTLER
              </span>
              <h2 className="text-2xl font-black text-white mt-2">WAKTUNYA!</h2>
            </div>

            <div className="bg-[#121214] p-4 rounded-2xl border border-gray-800 space-y-1">
              <p className="text-xs font-mono text-amber-400">Jam {activeAlarm.time_str}</p>
              <p className="text-base font-semibold text-gray-100">{activeAlarm.activity}</p>
            </div>

            <button
              onClick={stopAlarmSound}
              className="w-full bg-amber-500 hover:bg-amber-400 text-black font-extrabold py-3 rounded-xl transition text-xs shadow-lg"
            >
              🔕 Matikan Alarm
            </button>
          </div>
        </div>
      )}

      <div className="max-w-6xl mx-auto flex flex-col md:flex-row gap-5 min-h-[90vh] relative z-10">
        
        <div className="flex-1 flex flex-col bg-[#16161a] rounded-3xl border border-gray-800/80 shadow-2xl overflow-hidden backdrop-blur-xl">
          
          <div className="bg-[#1c1c22] px-6 py-4 border-b border-gray-800 flex items-center justify-between">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 rounded-2xl bg-gradient-to-tr from-amber-600 to-amber-400 flex items-center justify-center text-xl shadow-lg shadow-amber-500/20">
                🤖
              </div>
              <div>
                <h1 className="text-base font-extrabold text-white flex items-center gap-2">
                  FitStyle Butler
                </h1>
                <p className="text-[11px] text-amber-400/80 font-medium truncate max-w-[180px]">
                  {user ? `👤 ${user.name}` : "Mode Guest (Belum Login)"}
                </p>
              </div>
            </div>

            <div className="flex items-center gap-3">
              {!user ? (
                <CustomGoogleButton onSuccess={handleLoginSuccess} />
              ) : (
                <div className="flex items-center gap-2 bg-[#121215] border border-gray-800 px-3 py-1.5 rounded-full">
                  <img src={user.picture} alt="Profile" className="w-6 h-6 rounded-full border border-amber-500" />
                  <span className="text-xs font-semibold text-gray-200">{user.given_name || user.name}</span>
                  <button onClick={handleLogout} className="ml-1 text-[10px] bg-red-500/20 text-red-400 hover:bg-red-500 hover:text-white px-2 py-0.5 rounded-full transition">
                    Logout
                  </button>
                </div>
              )}
              <button onClick={() => setShowQR(!showQR)} className="text-xs bg-amber-500/10 hover:bg-amber-500/20 border border-amber-500/30 text-amber-400 p-2 rounded-full transition">
                📱
              </button>
            </div>
          </div>

          {showQR && (
            <div className="bg-[#1c1c24] p-4 border-b border-amber-500/20 flex flex-col items-center justify-center space-y-2">
              <div className="bg-white p-2.5 rounded-2xl">
                <QRCodeSVG value={mobileUrl} size={130} />
              </div>
              <p className="text-[11px] text-amber-400 text-center">Scan untuk membuka di HP!</p>
            </div>
          )}

          <div className="flex-1 overflow-y-auto p-5 space-y-4 max-h-[58vh]">
            {messages.length === 0 && (
              <div className="h-full flex flex-col items-center justify-center text-center space-y-2 opacity-60 my-10">
                <div className="text-4xl">💬</div>
                <p className="text-xs text-gray-400 max-w-xs">
                  {user ? `Halo ${user.given_name || user.name}! Data agenda kamu tersimpan permanen di database.` : "Silakan Login Google agar agenda tidak hilang saat di-refresh!"}
                </p>
              </div>
            )}

            {messages.map((msg, idx) => (
              <div key={idx} className={`flex ${msg.role === "user" ? "justify-end" : "justify-start"}`}>
                {msg.role === "user" ? (
                  <div className="bg-amber-500 text-black font-semibold px-4 py-2.5 rounded-2xl max-w-[80%] text-xs shadow-md">
                    {msg.text}
                  </div>
                ) : (
                  <div className="bg-[#202026] border border-gray-800/80 p-3.5 rounded-2xl max-w-[90%] text-xs text-gray-200 shadow-md">
                    <p>{msg.data?.reply}</p>
                  </div>
                )}
              </div>
            ))}
            {loading && <p className="text-xs text-amber-400/80 italic animate-pulse">Butler mencatat ke database...</p>}
            <div ref={chatEndRef} />
          </div>

          <div className="px-4 py-2 bg-[#18181c] border-t border-gray-800/60 flex items-center gap-2 overflow-x-auto">
            {quickChips.map((chip, idx) => (
              <button key={idx} onClick={() => sendMessage(chip)} className="text-[10px] bg-[#22222a] border border-gray-700/60 text-gray-300 hover:text-amber-400 px-2.5 py-1 rounded-full whitespace-nowrap transition">
                {chip}
              </button>
            ))}
          </div>

          <div className="p-4 bg-[#1c1c22] border-t border-gray-800 flex gap-2">
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && sendMessage()}
              placeholder='Ketik: "ingetin jam 14:30 meeting"'
              className="flex-1 bg-[#121215] border border-gray-700/80 rounded-2xl px-4 py-2.5 text-xs text-white focus:outline-none focus:border-amber-500"
            />
            <button onClick={() => sendMessage()} className="bg-amber-500 text-black font-extrabold px-5 py-2.5 rounded-2xl hover:bg-amber-400 text-xs">
              Kirim
            </button>
          </div>
        </div>

        <div className="w-full md:w-80 bg-[#16161a] rounded-3xl border border-gray-800/80 p-5 flex flex-col justify-between space-y-5 shadow-2xl">
          <div className="space-y-3">
            <div className="flex items-center justify-between pb-3 border-b border-gray-800">
              <h2 className="text-xs font-extrabold uppercase text-amber-500 flex items-center gap-2">
                <span>📋</span> Agenda Database
              </h2>
              <span className="text-[10px] bg-amber-500/10 text-amber-400 px-2.5 py-0.5 rounded-full font-bold">
                {reminders.length} Saved
              </span>
            </div>

            <div className="space-y-2 max-h-[30vh] overflow-y-auto pr-1">
              {reminders.length === 0 ? (
                <p className="text-center text-[11px] text-gray-500 py-6 italic">Database kosong.</p>
              ) : (
                reminders.map((rem) => (
                  <div key={rem.id} className="bg-[#202026] border border-gray-800/80 p-3 rounded-2xl flex items-start justify-between gap-2 shadow-sm">
                    <div>
                      <span className="text-[10px] font-mono font-bold text-amber-400 bg-amber-500/10 border border-amber-500/20 px-2 py-0.5 rounded-lg">
                        {rem.time_str}
                      </span>
                      <p className="text-xs font-medium text-gray-200 mt-2 line-clamp-2">{rem.activity}</p>
                    </div>
                    <span className="text-[9px] text-green-400 bg-green-500/10 px-1.5 py-0.5 rounded border border-green-500/20">DB</span>
                  </div>
                ))
              )}
            </div>
          </div>

          <div className="bg-[#1c1c22] p-4 rounded-2xl border border-gray-800 space-y-3">
            <h3 className="text-xs font-bold text-amber-400 uppercase">🔔 Suara Alarm</h3>
            <select
              value={selectedPresetSound}
              onChange={(e) => setSelectedPresetSound(e.target.value)}
              className="w-full bg-[#121215] border border-gray-700 text-xs text-amber-400 font-semibold rounded-xl p-2"
            >
              <option value="beep">📻 Digital Beep</option>
              <option value="bell">🔔 Classic Bell</option>
              <option value="chime">✨ Cute Chime</option>
            </select>

            <button onClick={() => triggerAlarmAlert()} className="w-full bg-amber-500/10 border border-amber-500/30 text-amber-400 text-xs py-2 rounded-xl font-bold">
              ▶️ Tes Suara
            </button>
          </div>

        </div>
      </div>
    </main>
  );
}

export default function Home() {
  return (
    <GoogleOAuthProvider clientId={GOOGLE_CLIENT_ID}>
      <ButlerApp />
    </GoogleOAuthProvider>
  );
}
