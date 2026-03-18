import { useEffect, useState } from "react";
import { getAccounts } from "../api/client.js";
import TransactionTable from "../components/transactions/TransactionTable.jsx";

export default function Transactions() {
  const [accounts, setAccounts] = useState([]);

  useEffect(() => {
    getAccounts().then(setAccounts);
  }, []);

  return (
    <div className="max-w-7xl mx-auto fade-in">
      <div className="mb-4">
        <h1 className="text-sm font-semibold text-txt-primary">Transactions</h1>
        <p className="text-xs text-txt-muted">Click any category cell to reassign it.</p>
      </div>
      <TransactionTable accounts={accounts} />
    </div>
  );
}
