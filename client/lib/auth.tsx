import { useQueryClient } from "@tanstack/react-query";
import { createContext, useContext, useEffect, useState } from "react";
import { api, ApiError, SIGNED_OUT, User } from "./api";

type Auth = {
  user: User | null;
  setUser: (user: User | null) => void;
};

const AuthContext = createContext<Auth>({ user: null, setUser: () => undefined });
export const useAuth = () => useContext(AuthContext);

export function AuthProvider({ children, signIn }: { children: React.ReactNode; signIn: React.ReactNode }) {
  const [user, setUserState] = useState<User | null | undefined>(undefined);
  const [error, setError] = useState("");
  const queries = useQueryClient();

  const setUser = (next: User | null) => {
    queries.clear(); // never show one account's data to another
    setUserState(next);
  };

  const check = () => {
    setError("");
    api.me().then(setUserState).catch((e) => {
      if (e instanceof ApiError && e.status === 401) setUserState(null);
      else setError(e.message);
    });
  };

  useEffect(() => {
    check();
    const signedOut = () => setUser(null);
    window.addEventListener(SIGNED_OUT, signedOut);
    return () => window.removeEventListener(SIGNED_OUT, signedOut);
  }, []);

  if (user === undefined) {
    return (
      <div className="grid min-h-screen place-items-center bg-[#0b0f14] p-6 text-center text-sm text-[#aeb7c5]">
        {error ? (
          <div role="alert">
            <p>{error}</p>
            <button onClick={check} className="mt-4 rounded bg-[#b5c8ff] px-4 py-2 font-semibold text-[#121925]">
              Try again
            </button>
          </div>
        ) : "Loading..."}
      </div>
    );
  }
  return <AuthContext.Provider value={{ user, setUser }}>{user ? children : signIn}</AuthContext.Provider>;
}
