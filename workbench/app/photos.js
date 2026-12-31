// Tiles from the project's photo sheets in assets/atlas: [sheet, column, row].
const byRobot = { 'Underwater robot': ['field', 0, 1], Quadruped: ['cards', 1, 1], Humanoid: ['service', 2, 2] };
const rules = [
  [/surg|patient|clinic|hospital|health|pharma|laborator/, ['cards', 0, 1]],
  [/exo|rehab|mobility|gait/, ['service', 1, 1]],
  [/weld|braz|solder joint/, ['cards', 0, 0]],
  [/pcb|circuit|board|solder|electronic|connector|chip|semicon/, ['industry', 0, 0]],
  [/tyre|tire|wheel|vehicle|automotive|body fram|\bcar\b/, ['industry', 1, 0]],
  [/fabric|textile|garment|denim|apparel|shirt|leather/, ['industry', 2, 0]],
  [/fruit|produce|food|bakery|meal|confection/, ['industry', 0, 1]],
  [/aircraft|aerospace|turbine engine/, ['industry', 1, 1]],
  [/ship|hull|marine|dock/, ['industry', 2, 1]],
  [/recycl|waste|bottle|scrap/, ['service', 0, 2]],
  [/pipe|sewer|duct|tunnel|utility/, ['field', 1, 2]],
  [/rail|track/, ['field', 1, 1]],
  [/airport|baggage|luggage/, ['field', 2, 1]],
  [/fire|rescue|disaster|emergency|security/, ['field', 2, 2]],
  [/mine|mining|quarry|haul/, ['field', 2, 0]],
  [/wind|solar|power line|tower|bridge/, ['field', 1, 0]],
  [/forest|wildlife|environment/, ['field', 0, 2]],
  [/farm|crop|agri|orchard|seed|field row/, ['field', 0, 0]],
  [/clean|sweep|sanit/, ['service', 2, 1]],
  [/floor|home|vacuum|hotel/, ['service', 0, 1]],
  [/serv|restaurant|hospitality|hotel/, ['service', 1, 0]],
  [/retail|shelf|store/, ['service', 0, 0]],
  [/film|camera|media|entertain/, ['service', 1, 2]],
  [/educat|training|school/, ['service', 2, 0]],
  [/mould|mold|plastic/, ['industry', 1, 2]],
  [/print|paper|label|packag/, ['industry', 2, 2]],
  [/mill|machin|grind|polish|cast|metal|forg/, ['industry', 0, 2]],
  [/carton|pallet|warehouse|logistic|parcel|tote/, ['cards', 1, 0]],
  [/construct|survey|site/, ['cards', 1, 1]],
];
const fallback = {
  Arm: ['cards', 0, 0], 'Mobile robot': ['cards', 1, 0], Drone: ['field', 1, 0], Gantry: ['industry', 2, 0],
  'Field robot': ['field', 0, 0], 'Assisted device': ['cards', 0, 1],
};
export function photoFor(task) {
  if (byRobot[task.robot]) return byRobot[task.robot];
  if (task.robot === 'Drone') return /forest|crop|farm|wildlife/i.test(task.sector + task.group) ? ['field', 0, 2] : ['field', 1, 0];
  // The task and process describe the picture better than the sector does.
  for (const text of [task.title + ' ' + task.group, task.sector]) {
    const found = rules.find(([pattern]) => pattern.test(text.toLowerCase()));
    if (found) return found[1];
  }
  return fallback[task.robot] ?? ['cards', 0, 0];
}
export function photoStyle(sheet, column, row) {
  const steps = sheet === 'cards' ? 1 : 2;
  return {
    backgroundImage: 'url(/atlas/' + sheet + '.webp)',
    backgroundSize: (steps + 1) * 100 + '% ' + (steps + 1) * 100 + '%',
    backgroundPosition: (column / steps) * 100 + '% ' + (row / steps) * 100 + '%',
  };
}
