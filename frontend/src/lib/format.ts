/** Shows halves the way the design writes them: 7.5 → "7½" (DESIGN.md §3, typesetting). */
export function formatValue(value: number): string {
  const whole = Math.trunc(value);
  const fraction = Math.abs(value - whole);
  if (Math.abs(fraction - 0.5) < 1e-9) return `${whole === 0 && value < 0 ? "−0" : whole}½`;
  const text = Number.isInteger(value) ? String(value) : value.toFixed(2).replace(/0+$/, "");
  return text.replace("-", "−");
}
