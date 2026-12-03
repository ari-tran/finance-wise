import { useState, type FormEvent, type MouseEvent } from "react";
import { errorText, postJson } from "../api";

interface LoginProps {
  onLogin: (name: string, userId: number) => void;
}

// One form for both logging in and signing up.
function Login({ onLogin }: LoginProps) {
  const [isSignup, setIsSignup] = useState(false);
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError("");
    try {
      const data = isSignup
        ? await postJson("/signup", { name, email, password })
        : await postJson("/login", { email, password });
      onLogin(data.name, data.user_id);
    } catch (err) {
      setError(errorText(err));
    }
  }

  function switchMode(e: MouseEvent) {
    e.preventDefault(); // stop the link from jumping to the top of the page
    setIsSignup(!isSignup);
    setError("");
  }

  return (
    <div className="page narrow">
      <h1>{isSignup ? "Create your account" : "Welcome back"}</h1>
      <p className="subtitle">
        {isSignup ? "Start making smarter purchase decisions." : "Log in to see your money in one place."}
      </p>

      <form className="panel" onSubmit={handleSubmit}>
        {isSignup && (
          <div className="field">
            <label>Name</label>
            <input type="text" value={name} onChange={(e) => setName(e.target.value)} required />
          </div>
        )}

        <div className="field">
          <label>Email</label>
          <input
            type="email"
            placeholder="email@ufl.edu"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            required
          />
        </div>

        <div className="field">
          <label>Password</label>
          <input
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            required
          />
        </div>

        {error && <p className="error">{error}</p>}

        <button type="submit" className="full">
          {isSignup ? "Sign Up" : "Log In"}
        </button>

        <p className="switch">
          {isSignup ? "Already have an account? " : "Don't have an account? "}
          <a href="#" onClick={switchMode}>
            {isSignup ? "Log in" : "Sign up"}
          </a>
        </p>
      </form>
    </div>
  );
}

export default Login;
