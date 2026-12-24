import { useEffect, useState } from "react";
import { accountRequest, reloadSession } from "../services/accounts";

export default function DevAccounts({ csrf }: { csrf: string }) {
  const [aliases, setAliases] = useState<string[]>([]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  useEffect(() => {
    const controller = new AbortController();
    accountRequest<string[]>("dev-accounts", { signal: controller.signal })
      .then(setAliases)
      .catch(() => {});
    return () => controller.abort();
  }, []);
  if (!aliases.length) return null;
  async function enter(alias: string) {
    if (!alias) return;
    setBusy(true);
    try {
      await accountRequest("dev-accounts", {
        method: "POST",
        body: { alias },
        csrf,
      });
      reloadSession("/panel");
    } catch (e) {
      setError(e instanceof Error ? e.message : "Falló el ingreso.");
      setBusy(false);
    }
  }
  return (
    <aside>
      <label>
        Cuenta de prueba local
        <select
          disabled={busy}
          value=""
          onChange={(e) => void enter(e.target.value)}
        >
          <option value="">Elegí una cuenta</option>
          {aliases.map((alias) => (
            <option key={alias}>{alias}</option>
          ))}
        </select>
      </label>
      {error && <p role="alert">{error}</p>}
    </aside>
  );
}
