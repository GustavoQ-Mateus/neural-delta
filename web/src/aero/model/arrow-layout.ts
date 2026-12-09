export const LONGEST_ARROW = 2.2;
export const ARROW_CLEARANCE = 0.14;

const LEADER_OFFSET = 18;
const EDGE_MARGIN = 8;
const LABEL_SPACING = 6;

export type LabelRequest = { x: number; y: number; width: number; height: number };
export type LabelPosition = { left: number; top: number };
export type View = { width: number; height: number };

export function arrowLength(force: number, largest: number): number {
  return largest === 0 ? 0 : (Math.abs(force) / largest) * LONGEST_ARROW;
}

export function separateLabels(labels: LabelRequest[], view: View): LabelPosition[] {
  const wanted = labels.map((label) => ({
    left: clamp(label.x + LEADER_OFFSET, view.width - label.width),
    top: clamp(label.y - LEADER_OFFSET - label.height, view.height - label.height),
    height: label.height,
  }));
  const topToBottom = wanted.map((_, index) => index).sort((first, second) => wanted[first].top - wanted[second].top);

  topToBottom.reduce((floor, index) => {
    const box = wanted[index];
    box.top = Math.max(box.top, floor);

    return box.top + box.height + LABEL_SPACING;
  }, EDGE_MARGIN);
  topToBottom.reduceRight((ceiling, index) => {
    const box = wanted[index];
    box.top = Math.min(box.top, ceiling - box.height);

    return box.top - LABEL_SPACING;
  }, view.height - EDGE_MARGIN);

  return wanted.map(({ left, top }) => ({ left, top }));
}

function clamp(value: number, room: number): number {
  return Math.max(EDGE_MARGIN, Math.min(value, room - EDGE_MARGIN));
}
