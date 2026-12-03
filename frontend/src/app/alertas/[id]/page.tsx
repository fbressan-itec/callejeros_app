import type { Metadata } from "next";
import { Suspense } from "react";

import { AlertDetailView } from "@/components/alerts/AlertDetailView";
import { LoadingScreen } from "@/components/ui/LoadingScreen";

export const metadata: Metadata = {
  title: "Alerta Callejeros — Callejeros Río Cuarto",
  description:
    "Mirá los datos de esta alerta y ayudá a un animal en la calle en Río Cuarto.",
};

async function AlertDetailRoute({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const { id } = await params;
  return <AlertDetailView rawId={id} />;
}

export default function AlertDetailPage({
  params,
}: PageProps<"/alertas/[id]">) {
  return (
    <Suspense fallback={<LoadingScreen message="Cargando alerta..." />}>
      <AlertDetailRoute params={params} />
    </Suspense>
  );
}
