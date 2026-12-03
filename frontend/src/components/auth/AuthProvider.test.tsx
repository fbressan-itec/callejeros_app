import { act } from "@testing-library/react";
import { hydrateRoot } from "react-dom/client";
import { renderToString } from "react-dom/server";
import { afterEach, describe, expect, it, vi } from "vitest";

import {
  AuthContext,
  type AuthContextValue,
  useAuth,
} from "@/components/auth/AuthProvider";

function makeAuth(): AuthContextValue {
  return {
    user: {
      id: 7,
      email: "miembro@callejeros.ar",
      first_name: "Tomás",
      last_name: "Gómez",
      phone: "358 4111111",
      is_phone_verified: true,
      photo: null,
      role: { code: "member", name: "Miembro" },
    },
    isAuthenticated: true,
    isLoading: false,
    login: vi.fn(),
    logout: vi.fn(),
    setSession: vi.fn(),
  };
}

function Greeting() {
  const { user, isLoading } = useAuth();
  if (isLoading) return <p>Cargando</p>;
  return <p>{user ? `Cuenta activa: ${user.first_name}` : "Bienvenido"}</p>;
}

function Tree({ auth }: { auth: AuthContextValue }) {
  return (
    <AuthContext.Provider value={auth}>
      <Greeting />
    </AuthContext.Provider>
  );
}

describe("useAuth", () => {
  afterEach(() => {
    document.body.innerHTML = "";
  });

  it("en el servidor responde sin sesión y cargando", () => {
    expect(renderToString(<Tree auth={makeAuth()} />)).toBe("<p>Cargando</p>");
  });

  it("hidrata sin diferencias aunque la sesión ya esté cargada", async () => {
    // En el servidor no hay sesión: `AuthProvider` arranca vacío y cargando
    const serverAuth = {
      ...makeAuth(),
      user: null,
      isAuthenticated: false,
      isLoading: true,
    };
    const auth = makeAuth();
    const container = document.createElement("div");
    container.innerHTML = renderToString(<Tree auth={serverAuth} />);
    document.body.appendChild(container);
    const onRecoverableError = vi.fn();

    await act(async () => {
      hydrateRoot(container, <Tree auth={auth} />, { onRecoverableError });
    });

    expect(onRecoverableError).not.toHaveBeenCalled();
    expect(container.textContent).toBe("Cuenta activa: Tomás");
  });
});
