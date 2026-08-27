"use client";

import { useEffect, useState } from "react";

const WIDGET_URL = "https://discord.com/api/guilds/751761831177093130/widget.json";

interface WidgetMember { id: string; avatar_url: string }
interface WidgetData { presence_count: number; members: WidgetMember[] }

export default function SupportWidget() {
  const [data, setData] = useState<WidgetData | null>(null);

  useEffect(() => {
    fetch(WIDGET_URL)
      .then((r) => (r.ok ? r.json() : null))
      .then(setData)
      .catch(() => {});
  }, []);

  if (!data) return null;
  const members = data.members?.slice(0, 5) ?? [];

  return (
    <p className="flex items-center gap-2.5 text-[13px] text-ink-2">
      <span className="flex -space-x-1.5">
        {members.map((m) => (
          <img
            key={m.id}
            src={m.avatar_url}
            alt=""
            width={22}
            height={22}
            loading="lazy"
            className="h-[22px] w-[22px] rounded-full border-2 border-surface-1 object-cover"
          />
        ))}
      </span>
      <span className="h-1.5 w-1.5 rounded-full bg-ok" aria-hidden="true" />
      <span>
        <span className="font-medium tabular-nums text-ink">{data.presence_count}</span> online in the support server
      </span>
    </p>
  );
}
