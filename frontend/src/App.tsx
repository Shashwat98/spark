import { useEffect, useState } from "react";

type Health = { status: "ok"; db: "ok" | "down" };

// Placeholder shell for P1-01: proves Vite, React and the API proxy work.
// The real shell and navigation come in P1-10.
export default function App() {
  const [health, setHealth] = useState<Health | null>(null);
  const [reachable, setReachable] = useState(true);

  useEffect(() => {
    fetch("/health")
      .then((r) => r.json() as Promise<Health>)
      .then(setHealth)
      .catch(() => setReachable(false));
  }, []);

  return (
    <main className="p-6">
      <h1 className="text-2xl">Spark</h1>
      <p>
        {!reachable
          ? "Laptop offline"
          : health
            ? `API ${health.status} · database ${health.db}`
            : "Checking the laptop…"}
      </p>
    </main>
  );
}
