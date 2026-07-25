"use client";

import { useEffect, useState } from "react";

const WIDGET_URL = "https://discord.com/api/guilds/751761831177093130/widget.json";

interface WidgetMember {
  id: string;
  avatar_url: string;
}

interface WidgetData {
  presence_count: number;
  members: WidgetMember[];
}

export default function SupportWidget() {
  const [data, setData] = useState<WidgetData | null>(null);

  useEffect(() => {
    fetch(WIDGET_URL)
      .then((r) => (r.ok ? r.json() : null))
      .then(setData)
      .catch(() => {});
  }, []);

  if (!data) return null;

  const members = data.members?.slice(0, 6) ?? [];

  return (
    <div className="surface rounded-xl p-5 inline-flex items-center gap-4">
      <div className="flex -space-x-2">
        {members.map((m) => (
          <img
            key={m.id}
            src={m.avatar_url}
            alt=""
            className="w-8 h-8 rounded-full border-2 border-zinc-950 object-cover"
          />
        ))}
      </div>
      <div className="text-left">
        <p className="text-sm font-semibold text-white flex items-center gap-1.5">
          <span className="w-1.5 h-1.5 rounded-full bg-emerald-500" />
          {data.presence_count} online now
        </p>
        <p className="text-xs text-zinc-400">in the support server</p>
      </div>
    </div>
  );
}
