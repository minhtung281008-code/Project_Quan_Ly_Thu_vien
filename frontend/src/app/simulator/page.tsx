import type { Metadata } from "next";
import { Navbar } from "@/components/layout/Navbar";
import { SimulatorFullClient } from "@/components/library/SimulatorFullClient";
import { VALID_SIMULATOR_NODES } from "@/lib/shelfMap";

export const metadata: Metadata = {
  title: "Mô phỏng 3D — Thư Viện Số",
  description:
    "Khám phá không gian 3 tầng Thư viện FPT HCMC trực quan 3D với quản lý, thủ thư và 43 môn Khoa học dữ liệu ứng dụng.",
};

interface SimulatorPageProps {
  searchParams: Promise<{ node?: string }>;
}

export default async function SimulatorPage({
  searchParams,
}: SimulatorPageProps) {
  const params = await searchParams;
  const nodeParam =
    params.node && VALID_SIMULATOR_NODES.has(params.node) ? params.node : "";
  const iframeSrc = nodeParam
    ? `/simulator-3d.html?node=${encodeURIComponent(nodeParam)}`
    : "/simulator-3d.html";

  return (
    <div className="flex h-screen flex-col overflow-hidden bg-[#16181c]">
      <Navbar />
      <main className="relative flex-1 overflow-hidden">
        <SimulatorFullClient iframeSrc={iframeSrc} />
      </main>
    </div>
  );
}
