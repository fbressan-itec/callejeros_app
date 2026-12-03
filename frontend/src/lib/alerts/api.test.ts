import { afterEach, describe, expect, it, vi } from "vitest";

import {
  fetchAlertById,
  fetchAlertMarkers,
  fetchAlerts,
} from "@/lib/alerts/api";
import { buildAlert } from "@/lib/alerts/testing";
import { api } from "@/lib/api/client";

describe("API de alertas", () => {
  const getSpy = vi.spyOn(api, "get");

  afterEach(() => {
    getSpy.mockReset();
  });

  it("pide el listado sin filtros", async () => {
    getSpy.mockResolvedValue({ count: 0, results: [] });
    await fetchAlerts({ page: 1 });
    expect(getSpy).toHaveBeenCalledWith("alerts/", expect.anything());
  });

  it("manda situación, estado y página", async () => {
    getSpy.mockResolvedValue({ count: 0, results: [] });
    await fetchAlerts({ situation: "lost", status: "resolved", page: 2 });
    expect(getSpy).toHaveBeenCalledWith(
      "alerts/?situation=lost&status=resolved&page=2",
      expect.anything(),
    );
  });

  it("pide la ficha", async () => {
    getSpy.mockResolvedValue(buildAlert({ id: 7 }));
    await fetchAlertById(7);
    expect(getSpy).toHaveBeenCalledWith("alerts/7/", expect.anything());
  });

  it("pide los marcadores del mapa", async () => {
    getSpy.mockResolvedValue([]);
    await fetchAlertMarkers();
    expect(getSpy).toHaveBeenCalledWith("alerts/map/", expect.anything());
  });
});
