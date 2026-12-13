export const LONGEST_ARROW = 2.2;
export const ARROW_CLEARANCE = 0.14;

const LEADER_OFFSET = 18;
const EDGE_MARGIN = 8;
const LABEL_SPACING = 6;

export type LabelRequest = { x: number; y: number; width: number; height: number };
export type LabelPosition = { left: number; top: number };
export type View = { width: number; height: number };

type Box = LabelPosition & { width: number; height: number };

export function arrowLength(force: number, largest: number): number {
  return largest === 0 ? 0 : (Math.abs(force) / largest) * LONGEST_ARROW;
}

export function separateLabels(labels: LabelRequest[], view: View): LabelPosition[] {
  const wanted: Box[] = labels.map((label) => ({
    left: clamp(label.x + LEADER_OFFSET, view.width - label.width),
    top: clamp(label.y - LEADER_OFFSET - label.height, view.height - label.height),
    width: label.width,
    height: label.height,
  }));
  const topToBottom = [...wanted].sort((first, second) => first.top - second.top);

  topToBottom.forEach((box, index) => {
    const above = topToBottom.slice(0, index).filter((other) => shareColumn(box, other));
    box.top = Math.max(box.top, EDGE_MARGIN, ...above.map((other) => other.top + other.height + LABEL_SPACING));
  });
  [...topToBottom].reverse().forEach((box) => {
    const below = topToBottom.slice(topToBottom.indexOf(box) + 1).filter((other) => shareColumn(box, other));
    const lowest = view.height - EDGE_MARGIN - box.height;
    box.top = Math.min(box.top, lowest, ...below.map((other) => other.top - LABEL_SPACING - box.height));
  });

  return wanted.map(({ left, top }) => ({ left, top }));
}

function shareColumn(first: Box, second: Box): boolean {
  return (
    first.left < second.left + second.width + LABEL_SPACING && second.left < first.left + first.width + LABEL_SPACING
  );
}

function clamp(value: number, room: number): number {
  return Math.max(EDGE_MARGIN, Math.min(value, room - EDGE_MARGIN));
}
