import { useState } from "react";
import ProfitabilityDashboard from "./Dashboard";
import SignIn, { getStoredToken, clearStoredToken } from "./SignIn";

export default function App() {
  const [token, setToken] = useState<string | null>(() => getStoredToken());

  if (!token) {
    return <SignIn onSuccess={(t) => setToken(t)} />;
  }
  return (
    <ProfitabilityDashboard
      onSignOut={() => {
        clearStoredToken();
        setToken(null);
      }}
    />
  );
}