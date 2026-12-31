"use client";

import React, { useEffect, useState } from "react";
import { MapPin, Users } from "lucide-react";
import { apiFetch, getAccessToken } from "@/lib/api";
import { PageHeader, StatusBadge } from "@/components/ui";

interface Parcel {
  id: string;
  parcel_code: string;
  district: string;
  state: string;
  area_sqft: number;
  latitude: number;
  longitude: number;
  ownership_history: { year: number; owner: string; event: string }[];
}

interface Nominee {
  id: string;
  nominee_name: string;
  relationship: string;
  contact_masked: string;
  release_condition: string;
}

export default function LandAndNomineePage() {
  const [parcels, setParcels] = useState<Parcel[]>([]);
  const [nominees, setNominees] = useState<Nominee[]>([]);
  const [parcelCode, setParcelCode] = useState("");
  const [district, setDistrict] = useState("Satara");
  const [nomName, setNomName] = useState("");
  const [rel, setRel] = useState("Spouse / Child");

  const load = async () => {
    if (!getAccessToken()) return;
    setParcels(await apiFetch<Parcel[]>("/community/land-parcels"));
    setNominees(await apiFetch<Nominee[]>("/community/nominees"));
  };

  useEffect(() => {
    load().catch(() => {});
  }, []);

  const addParcel = async (e: React.FormEvent) => {
    e.preventDefault();
    await apiFetch("/community/land-parcels", {
      method: "POST",
      body: JSON.stringify({ parcel_code: parcelCode, district, state: "Maharashtra", area_sqft: 2400, latitude: 17.68, longitude: 74.02 }),
    });
    setParcelCode("");
    await load();
  };

  const addNominee = async (e: React.FormEvent) => {
    e.preventDefault();
    await apiFetch("/community/nominees", {
      method: "POST",
      body: JSON.stringify({ nominee_name: nomName, relationship: rel, contact: "+919876543210" }),
    });
    setNomName("");
    await load();
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Land Parcels & Inheritance Nominees"
        subtitle="Track geotagged land plots with ownership history timelines and designate family nominees safely."
      />

      <div className="grid gap-6 lg:grid-cols-2">
        <div className="space-y-4">
          <form onSubmit={addParcel} className="tv-card grid gap-2 p-5 sm:grid-cols-3">
            <input required className="tv-input" placeholder="Survey / GAT No." value={parcelCode} onChange={(e) => setParcelCode(e.target.value)} />
            <input required className="tv-input" placeholder="District" value={district} onChange={(e) => setDistrict(e.target.value)} />
            <button type="submit" className="tv-btn-primary">Add Plot</button>
          </form>

          {parcels.map((p) => (
            <article key={p.id} className="tv-card space-y-3 p-5">
              <div className="flex items-start justify-between">
                <div>
                  <h3 className="flex items-center gap-1.5 font-bold">
                    <MapPin className="h-4 w-4" style={{ color: "var(--primary)" }} /> {p.parcel_code}
                  </h3>
                  <div className="text-xs" style={{ color: "var(--ink-muted)" }}>
                    {p.district}, {p.state} · {p.area_sqft} sq ft · ({p.latitude.toFixed(4)}, {p.longitude.toFixed(4)})
                  </div>
                </div>
                <StatusBadge status="verified" label="Geotagged" />
              </div>

              {/* Lightweight low-data SVG parcel pin (no heavy map tiles needed!) */}
              <svg viewBox="0 0 320 96" className="w-full rounded-xl border" style={{ background: "var(--ok-bg)", borderColor: "var(--border)" }} role="img" aria-label={`Coordinate overlay for ${p.parcel_code}`}>
                <line x1="0" y1="48" x2="320" y2="48" stroke="var(--border)" strokeDasharray="4 4" />
                <line x1="160" y1="0" x2="160" y2="96" stroke="var(--border)" strokeDasharray="4 4" />
                <polygon points="105,24 215,18 228,74 96,70" fill="color-mix(in srgb, var(--primary) 22%, transparent)" stroke="var(--primary)" strokeWidth="2" />
                <circle cx="160" cy="48" r="5" fill="var(--accent)" />
                <text x="12" y="86" fontSize="10" fill="var(--ink-muted)">Open-tile-ready overlay · {p.latitude.toFixed(3)}N, {p.longitude.toFixed(3)}E</text>
              </svg>

              <ol className="space-y-1 text-xs">
                {p.ownership_history.map((h, i) => (
                  <li key={i} className="rounded-lg px-2.5 py-1.5" style={{ background: "var(--bg-subtle)" }}>
                    <strong>{h.year}:</strong> {h.owner} — {h.event}
                  </li>
                ))}
              </ol>
            </article>
          ))}
        </div>

        <div className="space-y-4">
          <form onSubmit={addNominee} className="tv-card grid gap-2 p-5 sm:grid-cols-3">
            <input required className="tv-input" placeholder="Nominee name" value={nomName} onChange={(e) => setNomName(e.target.value)} />
            <input required className="tv-input" placeholder="Relationship" value={rel} onChange={(e) => setRel(e.target.value)} />
            <button type="submit" className="tv-btn-primary">Add Nominee</button>
          </form>

          <div className="space-y-2">
            <h2 className="flex items-center gap-2 text-lg font-bold"><Users className="h-5 w-5" /> Family Nominees</h2>
            {nominees.map((n) => (
              <div key={n.id} className="tv-card space-y-1 p-4">
                <div className="flex items-center justify-between">
                  <div className="font-bold">{n.nominee_name}</div>
                  <StatusBadge status="verified" label={n.relationship} />
                </div>
                <div className="text-xs" style={{ color: "var(--ink-muted)" }}>Release rule: {n.release_condition}</div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}
