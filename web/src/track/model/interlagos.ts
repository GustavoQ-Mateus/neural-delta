export const SOURCES = {
  zones: "https://www.planetf1.com/news/fia-brazilian-grand-prix-2026-interlagos",
  zonesSecond:
    "https://www.sportscapemagazine.com/blog/2026-sao-paulo-gp-track-map-reveals-two-straight-mode-zones-at-interlagos",
  places:
    "https://www.band.com.br/esportes/velocidade/voce-sabia-confira-os-nomes-e-das-cruvas-do-autodromo-de-interlagos",
  curves: "https://github.com/TUMFTM/racetrack-database",
} as const;

export const CURVES = [370, 460, 640, 1425, 1595, 2030, 2165, 2335, 2455, 2780, 3010, 3265, 3390, 3665, 4045];
export const ACTIVE_AERO_ZONES = [
  { from: 3800, to: 290 },
  { from: 800, to: 1300 },
];
export const OVERTAKE = { detection: 3320, activation: 3480 };
export const PLACES = [
  [300, "mainStraight"],
  [540, "sennaS"],
  [800, "sunCurve"],
  [1340, "oppositeStraight"],
  [1720, "lake"],
  [2250, "horseshoe"],
  [2400, "laranjinha"],
  [2600, "pinheirinho"],
  [2860, "duckBill"],
  [3130, "dive"],
  [3340, "junction"],
  [3900, "pitHill"],
  [Infinity, "mainStraight"],
] as const;

export type PlaceKey = (typeof PLACES)[number][1];

export function placeKeyAt(distance: number): PlaceKey {
  return PLACES.find(([until]) => distance < until)?.[1] ?? PLACES[0][1];
}
