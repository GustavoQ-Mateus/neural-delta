import type { ReactNode } from "react";

type TrackHeaderProps = {
  title: string;
  detail?: string;
  links: ReactNode;
  children?: ReactNode;
};

export function TrackHeader({ title, detail, links, children }: TrackHeaderProps) {
  return (
    <header className="track-top">
      <div className="track-heading">
        <h1 className="track-title">{title}</h1>
        {detail && <p className="track-identity">{detail}</p>}
      </div>
      {children}
      <div className="track-links">{links}</div>
    </header>
  );
}
