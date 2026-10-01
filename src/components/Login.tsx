import { useState, type FormEvent } from "react";

interface LoginProps {
  onLogin: (name: string) => void;
}

function Login({ onLogin }: LoginProps) {
  const [isSignup, setIsSignup] = useState(false);
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError("");

    const url = isSignup ? "http://localhost:8000/signup" : "http://localhost:8000/login";
    const body = isSignup ? { name, email, password } : { email, password };

    try {
      const res = await fetch(url, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
      });
      const data = await res.json();

      if (!res.ok) {
        setError(data.detail);
        return;
      }

      onLogin(data.name);
    } catch {
      setError("Could not connect to the server");
    }
  }

  return (
    <div>
      <h1>{isSignup ? "Sign Up" : "Log In"}</h1>

      <form onSubmit={handleSubmit}>
        {isSignup && (
          <div>
            <label>Name</label>
            <input
              type="text"
              // placeholder="Name"
              value={name}
              onChange={(e) => setName(e.target.value)}
              required
            />
          </div>
        )}

        <div>
          <label>Email</label>
          <input
            type="email"
            placeholder="email@ufl.edu"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            required
          />
        </div>

        <div>
          <label>Password</label>
          <input
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            required
          />
        </div>

        {error && <p className="error">{error}</p>}

        <button type="submit">{isSignup ? "Sign Up" : "Log In"}</button>

        <p className="switch">
          {isSignup ? "Already have an account? " : "Don't have an account? "}
          <a
            href="#"
            onClick={() => {
              setIsSignup(!isSignup);
              setError("");
            }}
          >
            {isSignup ? "Log in" : "Sign up"}
          </a>
        </p>
      </form>
    </div>
  );
}

export default Login;
