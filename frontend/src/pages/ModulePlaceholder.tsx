interface ModulePlaceholderProps {
  title: string;
  phase: string;
  description: string;
}

export function ModulePlaceholder({ title, phase, description }: ModulePlaceholderProps) {
  return (
    <div className="space-y-4">
      <div className="flex items-center gap-3">
        <h1 className="text-2xl font-semibold tracking-tight text-slate-900">{title}</h1>
        <span className="rounded-full bg-indigo-50 px-2.5 py-0.5 text-xs font-medium text-indigo-700 ring-1 ring-indigo-200">
          Scheduled: {phase}
        </span>
      </div>
      <div className="rounded-xl border border-dashed border-slate-300 bg-white p-8 text-sm text-slate-600">
        {description}
      </div>
    </div>
  );
}
