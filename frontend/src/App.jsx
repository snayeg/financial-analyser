import { Routes, Route, Navigate } from "react-router-dom";
import Navbar from "./components/layout/Navbar.jsx";
import Dashboard from "./pages/Dashboard.jsx";
import Transactions from "./pages/Transactions.jsx";
import Accounts from "./pages/Accounts.jsx";
import Settings from "./pages/Settings.jsx";
import Chat from "./pages/Chat.jsx";

export default function App() {
  return (
    <div className="flex flex-col h-full bg-bg-base text-txt-primary">
      <Navbar />
      <main className="flex-1 overflow-auto p-4">
        <Routes>
          <Route path="/"             element={<Dashboard />} />
          <Route path="/transactions" element={<Transactions />} />
          <Route path="/accounts"     element={<Accounts />} />
          <Route path="/settings"     element={<Settings />} />
          <Route path="/chat"         element={<Chat />} />
          <Route path="*"             element={<Navigate to="/" replace />} />
        </Routes>
      </main>
    </div>
  );
}
