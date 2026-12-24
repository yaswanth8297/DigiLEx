export const MODULE_ACCENTS = {
  citizen: {
    primaryBg: "bg-citizen-600 hover:bg-citizen-700",
    primaryText: "text-citizen-600",
    softBg: "bg-citizen-50",
    softText: "text-citizen-700",
    border: "border-citizen-600",
    focus: "focus-citizen",
    tabActive: "border-citizen-600 text-citizen-700",
    heading: "text-ink",
  },
  lawyer: {
    primaryBg: "bg-lawyer-700 hover:bg-lawyer-800",
    primaryText: "text-lawyer-700",
    softBg: "bg-lawyer-50",
    softText: "text-lawyer-900",
    border: "border-lawyer-700",
    focus: "focus-lawyer",
    tabActive: "border-lawyer-700 text-lawyer-900",
    heading: "text-lawyer-900",
  },
  admin: {
    primaryBg: "bg-admin-800 hover:bg-admin-900",
    primaryText: "text-admin-800",
    softBg: "bg-admin-50",
    softText: "text-admin-800",
    border: "border-admin-800",
    focus: "focus-admin",
    tabActive: "border-admin-800 text-admin-800",
    heading: "text-admin-800",
  },
};

export function getModuleAccent(module = "citizen") {
  return MODULE_ACCENTS[module] || MODULE_ACCENTS.citizen;
}
