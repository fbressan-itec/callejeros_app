import { afterEach, describe, expect, it, vi } from "vitest";

import {
  fetchAlertModerationQueue,
  getFullName,
  hideAlert,
  hideAlertSchema,
  MAX_HIDDEN_REASON_LENGTH,
} from "@/lib/alerts/moderation";
import { buildModerationAlert } from "@/lib/alerts/testing";
import { api } from "@/lib/api/client";

describe("moderación de alertas", () => {
  const getSpy = vi.spyOn(api, "get");

  afterEach(() => {
    getSpy.mockReset();
  });

  it.each([
    ["open", "alerts/moderation/?status=open&hidden=false"],
    ["resolved", "alerts/moderation/?status=resolved&hidden=false"],
    ["hidden", "alerts/moderation/?hidden=true"],
  ] as const)("el filtro %s pide %s", async (filter, path) => {
    getSpy.mockResolvedValue({ count: 0, results: [] });
    await fetchAlertModerationQueue(filter);
    expect(getSpy).toHaveBeenCalledWith(path, expect.anything());
  });

  it("suma la página desde la 2", async () => {
    getSpy.mockResolvedValue({ count: 0, results: [] });
    await fetchAlertModerationQueue("open", { page: 3 });
    expect(getSpy).toHaveBeenCalledWith(
      "alerts/moderation/?status=open&hidden=false&page=3",
      expect.anything(),
    );
  });

  it("oculta con el motivo", async () => {
    const postSpy = vi
      .spyOn(api, "post")
      .mockResolvedValue(buildModerationAlert({ is_hidden: true }));
    await hideAlert(8, "Es una publicidad.");
    expect(postSpy).toHaveBeenCalledWith(
      "alerts/8/hide/",
      { reason: "Es una publicidad." },
      expect.anything(),
    );
    postSpy.mockRestore();
  });

  it("el motivo es opcional pero tiene un largo máximo", () => {
    expect(hideAlertSchema.safeParse({ reason: "" }).success).toBe(true);
    const tooLong = hideAlertSchema.safeParse({
      reason: "a".repeat(MAX_HIDDEN_REASON_LENGTH + 1),
    });
    expect(tooLong.success).toBe(false);
    expect(tooLong.error?.issues[0]?.message).toBe(
      `El motivo no puede superar los ${MAX_HIDDEN_REASON_LENGTH} caracteres.`,
    );
  });

  it("arma el nombre completo", () => {
    expect(getFullName({ first_name: "Lucía", last_name: "Pérez" })).toBe(
      "Lucía Pérez",
    );
    expect(getFullName({ first_name: " ", last_name: "" })).toBe("Sin nombre");
  });
});
