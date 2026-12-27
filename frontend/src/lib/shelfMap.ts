export type SimulatorNodeId =
  | "sanh-chinh"
  | "cua-vao"
  | "khu-doc"
  | "cau-thang"
  | "tang-1"
  | "tang-2"
  | "tang-2-gallery";

export interface ShelfLocation {
  floor: string;
  shelf: string;
  zoneLabel: string;
  nodeId: SimulatorNodeId;
}

const DEFAULT_SHELF_LOCATION: ShelfLocation = {
  floor: "Tầng trệt",
  shelf: "Sảnh chính · Kho học liệu",
  zoneLabel: "Sảnh chính",
  nodeId: "sanh-chinh",
};

const CATEGORY_SHELF_MAP: Record<string, ShelfLocation> = {
  "Nền tảng CNTT & Lập trình": {
    floor: "Tầng trệt",
    shelf: "Kệ 000–300 · Tin học & Lập trình",
    zoneLabel: "Kệ 000–300",
    nodeId: "khu-doc",
  },
  "Cơ sở dữ liệu & Kỹ thuật dữ liệu": {
    floor: "Tầng trệt",
    shelf: "Kệ 000–300 · Dữ liệu & SQL",
    zoneLabel: "Kệ 000–300",
    nodeId: "khu-doc",
  },
  "Toán học & Thống kê Dữ liệu": {
    floor: "Tầng trệt",
    shelf: "Kệ 500–600 · Toán & Thống kê",
    zoneLabel: "Sảnh chính",
    nodeId: "sanh-chinh",
  },
  "Học máy, Học sâu & Trí tuệ nhân tạo": {
    floor: "Tầng 1",
    shelf: "Khu Tự học & Nghiên cứu AI",
    zoneLabel: "Tầng 1 · AI",
    nodeId: "tang-1",
  },
  "Dự án, Thực tập & Khởi nghiệp": {
    floor: "Tầng 2",
    shelf: "Không gian Dự án & Quốc tế",
    zoneLabel: "Tầng 2 · Dự án",
    nodeId: "tang-2-gallery",
  },
  "Kỹ năng, Đạo đức & Lý luận chính trị": {
    floor: "Tầng trệt",
    shelf: "Kệ 700–900 · Kỹ năng & Lý luận",
    zoneLabel: "Sảnh chính",
    nodeId: "sanh-chinh",
  },
};

export const LIBRARY_3D_ZONES: ReadonlyArray<{
  nodeId: SimulatorNodeId;
  label: string;
}> = [
  { nodeId: "sanh-chinh", label: "Sảnh chính" },
  { nodeId: "khu-doc", label: "Kệ 000–300" },
  { nodeId: "tang-1", label: "Tầng 1 · AI" },
  { nodeId: "tang-2-gallery", label: "Tầng 2 · Dự án" },
];

export function getShelfLocation(category?: string | null): ShelfLocation {
  if (!category) return DEFAULT_SHELF_LOCATION;
  return CATEGORY_SHELF_MAP[category] ?? DEFAULT_SHELF_LOCATION;
}
