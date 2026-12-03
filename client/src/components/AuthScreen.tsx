"use client";

import type { FormEvent } from "react";
import { Icon } from "./Icon";
import type { AuthMode } from "../types";

type AuthScreenProps = {
  mode: AuthMode;
  email: string;
  password: string;
  busy: boolean;
  error: string;
  onEmailChange: (value: string) => void;
  onPasswordChange: (value: string) => void;
  onSubmit: (event: FormEvent<HTMLFormElement>) => void;
  onToggleMode: () => void;
};

export function AuthLoadingScreen() {
  return (
    <main className="auth-page">
      <div className="auth-loading">
        <span className="spinner" />
        <span>Checking your account...</span>
      </div>
    </main>
  );
}

export function AuthScreen({
  mode,
  email,
  password,
  busy,
  error,
  onEmailChange,
  onPasswordChange,
  onSubmit,
  onToggleMode,
}: AuthScreenProps) {
  const isLogin = mode === "login";

  return (
    <main className="auth-page">
      <section className="auth-card">
        <a className="brand auth-brand" href="/" aria-label="PageTurn home">
          <span className="brand-mark">
            <Icon name="sparkle" size={21} />
          </span>
          <span>pageturn</span>
        </a>
        <span className="section-kicker">YOUR READING COMPANION</span>
        <h1>{isLogin ? "Welcome back." : "Create your account."}</h1>
        <p className="auth-description">
          {isLogin
            ? "Sign in to pick up where you left off and see your PDF chats."
            : "Sign up to keep your documents and chat history in your own workspace."}
        </p>

        <form className="auth-form" onSubmit={onSubmit}>
          <label>
            Email address
            <input
              type="email"
              autoComplete="email"
              required
              value={email}
              onChange={(event) => onEmailChange(event.target.value)}
              placeholder="you@example.com"
            />
          </label>
          <label>
            Password
            <input
              type="password"
              autoComplete={isLogin ? "current-password" : "new-password"}
              minLength={isLogin ? 1 : 8}
              maxLength={128}
              required
              value={password}
              onChange={(event) => onPasswordChange(event.target.value)}
              placeholder="At least 8 characters"
            />
          </label>
          {error && (
            <p className="auth-error" role="alert">
              {error}
            </p>
          )}
          <button className="auth-submit" type="submit" disabled={busy}>
            {busy
              ? "Please wait..."
              : isLogin
                ? "Sign in"
                : "Create account"}
          </button>
        </form>

        <p className="auth-switch">
          {isLogin ? "New to PageTurn?" : "Already have an account?"}
          <button type="button" onClick={onToggleMode}>
            {isLogin ? "Create an account" : "Sign in"}
          </button>
        </p>
      </section>
    </main>
  );
}
