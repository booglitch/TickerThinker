"use client";

export function DashboardSkeleton() {
  return (
    <div className="space-y-6 animate-pulse">
      <div className="bg-white rounded-2xl border border-slate-200 p-6 h-32" />
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div className="bg-white rounded-2xl border border-slate-200 p-5 h-44" />
        <div className="bg-white rounded-2xl border border-slate-200 p-5 h-44" />
        <div className="bg-white rounded-2xl border border-slate-200 p-5 h-44" />
      </div>
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <div className="bg-white rounded-2xl border border-slate-200 p-5 h-80" />
        <div className="bg-white rounded-2xl border border-slate-200 p-5 h-80" />
      </div>
      <div className="bg-white rounded-2xl border border-slate-200 p-5 h-64" />
    </div>
  );
}
