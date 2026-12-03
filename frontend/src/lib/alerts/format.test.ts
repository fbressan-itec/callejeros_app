import { describe, expect, it } from "vitest";

import {
  formatTimeAgo,
  getAlertPublisherName,
  getPhoneHref,
} from "@/lib/alerts/format";
import { buildAlert } from "@/lib/alerts/testing";

const NOW = new Date("2026-12-03T12:00:00Z");

describe("formatTimeAgo", () => {
  it.each([
    ["2026-12-03T11:59:30Z", "Recién publicado"],
    ["2026-12-03T12:00:30Z", "Recién publicado"],
    ["2026-12-03T11:59:00Z", "Hace 1 minuto"],
    ["2026-12-03T11:42:00Z", "Hace 18 minutos"],
    ["2026-12-03T11:00:00Z", "Hace 1 hora"],
    ["2026-12-03T10:05:00Z", "Hace 1 hora"],
    ["2026-12-02T12:00:00Z", "Ayer"],
    ["2026-12-01T12:00:00Z", "Hace 2 días"],
    ["2026-11-30T12:00:00Z", "Hace 3 días"],
    ["no es una fecha", "Reciente"],
  ])("%s → %s", (date, expected) => {
    expect(formatTimeAgo(date, NOW)).toBe(expected);
  });
});

describe("getPhoneHref", () => {
  it("quita espacios y guiones y conserva el +", () => {
    expect(getPhoneHref("+54 358 412-3456")).toBe("tel:+543584123456");
  });
});

describe("getAlertPublisherName", () => {
  const { published_by: member } = buildAlert();

  it("muestra el nombre y la inicial del apellido", () => {
    expect(getAlertPublisherName(member)).toBe("Tomás G.");
    expect(getAlertPublisherName({ ...member, last_name: "" })).toBe("Tomás");
  });

  it("muestra completo el nombre de un refugio", () => {
    expect(
      getAlertPublisherName({
        ...member,
        first_name: "Refugio",
        last_name: "Patitas",
        role: { code: "verified_shelter", name: "Refugio verificado" },
      }),
    ).toBe("Refugio Patitas");
  });
});
