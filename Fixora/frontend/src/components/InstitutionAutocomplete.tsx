import { useEffect, useState } from "react";
import api from "../services/api";

export interface InstitutionOption {
  id: number;
  aishe_code: string | null;
  name: string;
  institution_type: string | null;
  state: string | null;
  district: string | null;
}

interface InstitutionAutocompleteProps {
  value: InstitutionOption | null;
  onChange: (institution: InstitutionOption | null) => void;
  placeholder?: string;
  className?: string;
}

export function InstitutionAutocomplete({
  value,
  onChange,
  placeholder = "Search institution by name or AISHE code...",
  className = "",
}: InstitutionAutocompleteProps) {
  const [query, setQuery] = useState(value?.name ?? "");
  const [results, setResults] = useState<InstitutionOption[]>([]);
  const [open, setOpen] = useState(false);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    setQuery(value?.name ?? "");
  }, [value]);

  useEffect(() => {
    const trimmed = query.trim();
    if (trimmed.length < 2 || (value && trimmed === value.name)) {
      setResults([]);
      return;
    }

    const timer = window.setTimeout(async () => {
      setLoading(true);
      try {
        const res = await api.get<InstitutionOption[]>("/institutions/search", {
          params: { q: trimmed, limit: 10 },
        });
        setResults(res.data);
        setOpen(true);
      } catch {
        setResults([]);
      } finally {
        setLoading(false);
      }
    }, 250);

    return () => window.clearTimeout(timer);
  }, [query, value]);

  return (
    <div className={`relative ${className}`}>
      <div className="flex items-center gap-2">
        <input
          type="text"
          value={query}
          onChange={(e) => {
            setQuery(e.target.value);
            if (value) onChange(null);
          }}
          onFocus={() => results.length > 0 && setOpen(true)}
          placeholder={placeholder}
          className="w-full rounded-lg border border-stone-300 bg-white px-3 py-2 text-sm text-stone-900 focus:border-emerald-600 focus:outline-none"
        />
        {value && (
          <button
            type="button"
            onClick={() => {
              onChange(null);
              setQuery("");
              setResults([]);
              setOpen(false);
            }}
            className="rounded-md border border-stone-300 px-2 py-1 text-xs text-stone-600 hover:bg-stone-100"
          >
            Clear
          </button>
        )}
      </div>

      {loading && (
        <div className="mt-1 text-xs text-stone-500">Searching institutions...</div>
      )}

      {open && results.length > 0 && (
        <ul className="absolute z-30 mt-1 max-h-60 w-full overflow-y-auto rounded-lg border border-stone-200 bg-white shadow-lg">
          {results.map((inst) => (
            <li key={inst.id}>
              <button
                type="button"
                onClick={() => {
                  onChange(inst);
                  setQuery(inst.name);
                  setOpen(false);
                }}
                className="w-full px-3 py-2 text-left text-sm hover:bg-emerald-50"
              >
                <div className="font-medium text-stone-900">{inst.name}</div>
                <div className="text-xs text-stone-500">
                  {[inst.aishe_code, inst.institution_type, inst.district, inst.state]
                    .filter(Boolean)
                    .join(" · ")}
                </div>
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
