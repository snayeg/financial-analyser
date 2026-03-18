import { NavLink } from "react-router-dom";
import { LayoutDashboard, List, Building2, Settings, Upload, Sun, Moon, MessageCircle } from "lucide-react";
import { useState, useEffect } from "react";
import UploadModal from "../upload/UploadModal.jsx";

const LINKS = [
  { to: "/",             label: "Dashboard",    Icon: LayoutDashboard },
  { to: "/transactions", label: "Transactions", Icon: List },
  { to: "/accounts",     label: "Accounts",     Icon: Building2 },
  { to: "/chat",         label: "Chat",         Icon: MessageCircle },
  { to: "/settings",     label: "Settings",     Icon: Settings },
];

export default function Navbar() {
  const [uploadOpen, setUploadOpen] = useState(false);
  const [theme, setTheme] = useState(
    () => localStorage.getItem("finterm-theme") || "dark"
  );

  useEffect(() => {
    document.documentElement.classList.toggle("light", theme === "light");
    localStorage.setItem("finterm-theme", theme);
  }, [theme]);

  return (
    <>
      <header className="flex items-center justify-between px-5 py-2.5 bg-bg-panel border-b border-bg-border shrink-0">
        {/* Logo */}
        <div className="flex items-center gap-2">
          <span className="text-neon-green font-mono font-bold text-sm tracking-widest">▮ FINTERM</span>
          <span className="text-txt-muted text-xs font-mono">v1.0</span>
        </div>

        {/* Nav links */}
        <nav className="flex items-center gap-1">
          {LINKS.map(({ to, label, Icon }) => (
            <NavLink
              key={to}
              to={to}
              end={to === "/"}
              className={({ isActive }) =>
                `flex items-center gap-1.5 px-3 py-1.5 rounded text-xs font-medium transition-colors
                ${isActive
                  ? "bg-bg-hover text-neon-green border border-bg-border"
                  : "text-txt-secondary hover:text-txt-primary hover:bg-bg-hover"
                }`
              }
            >
              <Icon size={13} />
              {label}
            </NavLink>
          ))}
        </nav>

        {/* Right controls */}
        <div className="flex items-center gap-2">
          {/* Theme toggle */}
          <button
            onClick={() => setTheme(t => t === "dark" ? "light" : "dark")}
            title={theme === "dark" ? "Switch to light mode" : "Switch to dark mode"}
            className="p-1.5 rounded text-txt-muted hover:text-txt-primary hover:bg-bg-hover transition-colors"
          >
            {theme === "dark" ? <Sun size={14} /> : <Moon size={14} />}
          </button>

          {/* Upload button */}
          <button
            onClick={() => setUploadOpen(true)}
            className="flex items-center gap-1.5 px-3 py-1.5 rounded bg-neon-green text-bg-base text-xs font-bold hover:opacity-90 transition-opacity"
          >
            <Upload size={13} />
            Upload PDF
          </button>
        </div>
      </header>

      {uploadOpen && <UploadModal onClose={() => setUploadOpen(false)} />}
    </>
  );
}
