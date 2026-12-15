// Pakistan Rupee formatting: Rs 1, Rs 1,500, Rs 1,500.50
export function pkr(value) {
  const n = Number(value);
  if (!Number.isFinite(n)) return "Rs —";
  const text = Number.isInteger(n)
    ? n.toLocaleString("en-PK")
    : n.toLocaleString("en-PK", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  return `Rs ${text}`;
}
