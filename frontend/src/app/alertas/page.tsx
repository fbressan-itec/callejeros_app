import type { Metadata } from "next";

import { AlertsView } from "@/components/alerts/AlertsView";

export const metadata: Metadata = {
  title: "Alerta Callejeros — Mapa y Reportes en Río Cuarto",
  description:
    "Visualizá en tiempo real mascotas perdidas, avistadas o en emergencia en Río Cuarto ordenadas por publicación reciente.",
};

export default function AlertasPage() {
  return <AlertsView />;
}
