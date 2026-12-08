"use client";

import React from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { BarChart3, PieChart as PieChartIcon } from "lucide-react";
import type { StatsCategoryPoint, StatsDailyPoint } from "@/types/library";

const CATEGORY_COLORS = [
  "#2563EB",
  "#EA580C",
  "#059669",
  "#7C3AED",
  "#0284C7",
  "#D97706",
  "#0F766E",
];

interface DashboardChartsProps {
  dailyTrends: StatsDailyPoint[];
  categories: StatsCategoryPoint[];
}

export function DashboardCharts({
  dailyTrends,
  categories,
}: DashboardChartsProps) {
  return (
    <div className="grid gap-6 lg:grid-cols-12">
      {/* Borrow & Return Trend Bar Chart */}
      <section className="rounded-2xl border border-[#E2E8F0] bg-white p-5 shadow-2xs sm:p-6 lg:col-span-7">
        <div className="mb-5 flex items-center justify-between gap-3">
          <div>
            <h2 className="text-base font-bold text-[#1E293B]">
              Xu hướng Mượn / Trả sách
            </h2>
            <p className="mt-0.5 text-xs text-[#475569]">
              Thống kê số lượt mượn mới và lượt trả theo ngày
            </p>
          </div>
          <div
            className="flex h-10 w-10 items-center justify-center rounded-xl bg-[#E9EFF8] text-[#2563EB]"
            aria-hidden="true"
          >
            <BarChart3 className="h-5 w-5" />
          </div>
        </div>

        {dailyTrends.length === 0 ? (
          <div className="flex h-72 items-center justify-center rounded-xl border border-dashed border-[#E2E8F0] bg-[#F8FAFC] text-sm text-[#475569]">
            Chưa có dữ liệu giao dịch mượn / trả để hiển thị biểu đồ.
          </div>
        ) : (
          <div className="h-72 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart
                data={dailyTrends}
                margin={{ top: 8, right: 12, left: -12, bottom: 4 }}
              >
                <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                <XAxis
                  dataKey="date"
                  tick={{ fill: "#475569", fontSize: 12 }}
                  axisLine={{ stroke: "#CBD5E1" }}
                />
                <YAxis
                  allowDecimals={false}
                  tick={{ fill: "#475569", fontSize: 12 }}
                  axisLine={{ stroke: "#CBD5E1" }}
                />
                <Tooltip
                  contentStyle={{
                    backgroundColor: "#FFFFFF",
                    borderColor: "#E2E8F0",
                    borderRadius: "12px",
                    fontSize: "12px",
                    color: "#1E293B",
                  }}
                />
                <Legend wrapperStyle={{ fontSize: "12px", paddingTop: "8px" }} />
                <Bar
                  dataKey="borrowed"
                  name="Lượt mượn"
                  fill="#2563EB"
                  radius={[6, 6, 0, 0]}
                  maxBarSize={36}
                />
                <Bar
                  dataKey="returned"
                  name="Lượt trả"
                  fill="#EA580C"
                  radius={[6, 6, 0, 0]}
                  maxBarSize={36}
                />
              </BarChart>
            </ResponsiveContainer>
          </div>
        )}
      </section>

      {/* Book Distribution by Category Donut Chart */}
      <section className="rounded-2xl border border-[#E2E8F0] bg-white p-5 shadow-2xs sm:p-6 lg:col-span-5">
        <div className="mb-5 flex items-center justify-between gap-3">
          <div>
            <h2 className="text-base font-bold text-[#1E293B]">
              Phân bố sách theo thể loại
            </h2>
            <p className="mt-0.5 text-xs text-[#475569]">
              Tỷ trọng đầu sách hiện có trong thư viện
            </p>
          </div>
          <div
            className="flex h-10 w-10 items-center justify-center rounded-xl bg-orange-50 text-[#EA580C]"
            aria-hidden="true"
          >
            <PieChartIcon className="h-5 w-5" />
          </div>
        </div>

        {categories.length === 0 ? (
          <div className="flex h-72 items-center justify-center rounded-xl border border-dashed border-[#E2E8F0] bg-[#F8FAFC] text-sm text-[#475569]">
            Chưa có dữ liệu thể loại sách.
          </div>
        ) : (
          <div className="h-72 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={categories}
                  dataKey="count"
                  nameKey="category"
                  cx="50%"
                  cy="45%"
                  innerRadius={52}
                  outerRadius={86}
                  paddingAngle={3}
                >
                  {categories.map((entry, idx) => (
                    <Cell
                      key={entry.category}
                      fill={CATEGORY_COLORS[idx % CATEGORY_COLORS.length]}
                    />
                  ))}
                </Pie>
                <Tooltip
                  contentStyle={{
                    backgroundColor: "#FFFFFF",
                    borderColor: "#E2E8F0",
                    borderRadius: "12px",
                    fontSize: "12px",
                    color: "#1E293B",
                  }}
                />
                <Legend
                  verticalAlign="bottom"
                  wrapperStyle={{ fontSize: "12px", paddingTop: "8px" }}
                />
              </PieChart>
            </ResponsiveContainer>
          </div>
        )}
      </section>
    </div>
  );
}
