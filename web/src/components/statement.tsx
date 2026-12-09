import type { ReactNode } from "react";

type StatementProps = {
  title: string;
  children: ReactNode;
};

export function Statement({ title, children }: StatementProps) {
  return (
    <main className="statement">
      <h1 className="statement-title">{title}</h1>
      <div className="statement-footer">{children}</div>
    </main>
  );
}
