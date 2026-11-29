/* SuperGut UI · the ten variables (4 stocks + 6 inputs) and a few derived numbers.
   One definition per variable: name, kind (stock|input), domain hue (money|cost|prod|know|market),
   icon, unit, what it means, what feeds it, and what kind of move changes it.
   Tooltips, dials, the map cards and the Manual all read from here. */
const VARS = {
  // ---- stocks: build up over time, change with a delay ----
  cash: {name: 'Cash', kind: 'stock', hue: 'money', icon: 'coin', unit: '€M', d: 1,
    what: 'Money in the bank. Pays for moves and absorbs losses.',
    fed: 'Profit each month, minus move budgets.',
    moves: 'Any move with a budget spends it; cost cuts and price rises protect it.'},
  knowledge: {name: 'Knowledge', kind: 'stock', hue: 'know', icon: 'flask', unit: '€M R&D', d: 1,
    what: 'Accumulated R&D. Slowly lifts product appeal and lowers unit cost.',
    fed: 'R&D spending arrives after a delay and depreciates slowly.',
    moves: 'R&D programmes, hiring engineers, licensing.'},
  customer_base: {name: 'Customers', kind: 'stock', hue: 'market', icon: 'people', unit: 'customers', d: 0,
    what: 'Installed base of buyers. A larger base keeps share sticky and lifts access.',
    fed: 'Grows with sales, decays as customers churn.',
    moves: 'Service, distributors, marketing, loyalty deals.'},
  capacity_stock: {key: 'capacity', name: 'Plant', kind: 'stock', hue: 'prod', icon: 'factory', unit: 'units/month', d: 1,
    what: 'Physical plant. Sets how much the firm can make before costs climb.',
    fed: 'New lines arrive months after they are paid for.',
    moves: 'New lines, plant expansions, outsourcing.'},
  // ---- inputs: what the price game uses this month ----
  marginal_cost: {name: 'Unit cost', kind: 'input', hue: 'cost', ic: 'cost', icon: 'tag', unit: 'index', d: 3, better: 'down',
    what: 'Cost of making one more unit. Lower cost lets the firm price lower or earn more.',
    fed: 'Knowledge, input-cost index, tariffs and lean moves.',
    moves: 'Lean programmes, supplier deals, automation.'},
  appeal: {name: 'Appeal', kind: 'input', hue: 'market', ic: 'appeal', icon: 'star', unit: 'index', d: 3,
    what: 'How much buyers want the product at equal prices.',
    fed: 'Knowledge and product moves.',
    moves: 'Product launches, design, quality, brand.'},
  capacity: {name: 'Capacity', kind: 'input', hue: 'prod', ic: 'capacity', icon: 'factory', unit: 'units/month', d: 1,
    what: 'Soft output cap this month. Running near it raises unit cost.',
    fed: 'The plant stock.',
    moves: 'Same as Plant: lines and expansions.'},
  market_access: {name: 'Access', kind: 'input', hue: 'market', ic: 'access', icon: 'door', unit: 'share of buyers', d: 3,
    what: 'Share of buyers who can actually buy from the firm.',
    fed: 'Customer base, distributors and market entry moves.',
    moves: 'Distributors, sales offices, new regions.'},
  fixed_cost: {name: 'Overhead', kind: 'input', hue: 'cost', ic: 'overhead', icon: 'building', unit: '€M/month', d: 2, better: 'down',
    what: 'Monthly fixed cost, paid whatever the sales.',
    fed: 'Plant size and organisation moves.',
    moves: 'Overhead cuts, new offices, bigger plants.'},
  wildcard: {name: 'Wildcard', kind: 'input', hue: 'money', ic: 'wild', icon: 'bolt', unit: '€M', d: 2,
    what: 'One-off money from a named cause (a settlement, a grant). Capped at about a quarter of monthly revenue.',
    fed: 'Narrated side effects and manual shocks.',
    moves: 'No move targets it directly.'},
  // ---- derived ----
  profit: {name: 'Profit', kind: 'derived', hue: 'money', icon: 'coin', unit: '€M/month', d: 2,
    what: 'Gross profit minus overhead plus wildcard, this month.', fed: 'The price game.', moves: 'Everything.'},
  share: {name: 'Market share', kind: 'derived', hue: 'market', icon: 'people', unit: '% of spend', d: 1,
    what: 'Share of buyer spending, including buyers who buy from no one here.', fed: 'The price game.', moves: 'Everything.'},
  price: {name: 'Price', kind: 'derived', hue: 'money', icon: 'tag', unit: 'normalised', d: 3,
    what: 'Price set by the Bertrand-Nash price game. Firms never type a price directly.', fed: 'All inputs of all firms.', moves: 'Indirectly, through the inputs.'},
};
const STOCK_KEYS = ['cash', 'knowledge', 'customer_base', 'capacity_stock'];
const INPUT_KEYS = ['marginal_cost', 'appeal', 'capacity', 'market_access', 'fixed_cost', 'wildcard'];
const stockKey = k => VARS[k].key || k;          // capacity_stock -> stocks.capacity
const FIRMS = ['F1', 'F2', 'F3'];
const FIRM_NAME = {F1: 'Vireon', F2: 'Firm 2', F3: 'Firm 3'};
const TIER = {
  success: ['✓ Success', 't-ok'], success_with_cost: ['✓ With a cost', 't-cost'],
  partial: ['◐ Partial', 't-part'], failure: ['✗ Failure', 't-fail'], none: ['— Held course', 't-part'],
};
// map a free-text change target (effect row "what") to a variable key, for glyph colour
function varForWhat(what) {
  const w = String(what || '').toLowerCase();
  if (w.includes('cash')) return 'cash';
  if (w.includes('knowledge') || w.includes('r&d')) return 'knowledge';
  if (w.includes('customer')) return 'customer_base';
  if (w.includes('plant') || w.includes('capacity')) return 'capacity';
  if (w.includes('unit cost') || w.includes('marginal')) return 'marginal_cost';
  if (w.includes('appeal')) return 'appeal';
  if (w.includes('access')) return 'market_access';
  if (w.includes('fixed') || w.includes('overhead')) return 'fixed_cost';
  if (w.includes('wildcard') || w.includes('one-off')) return 'wildcard';
  return null;
}
