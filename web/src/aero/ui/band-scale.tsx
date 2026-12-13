type BandScaleProps = {
  bands: { token: string; label: string }[];
};

export function BandScale({ bands }: BandScaleProps) {
  return (
    <ul className="aero-bands">
      {bands.map(({ token, label }) => (
        <li key={token}>
          <span className="aero-swatch" style={{ background: `var(${token})` }} aria-hidden="true" />
          {label}
        </li>
      ))}
    </ul>
  );
}
