import fs from 'node:fs';
import path from 'node:path';
import Studio from './studio';

function load(filename, fallback) {
  const location = path.resolve(process.cwd(), filename);
  return fs.existsSync(location) ? JSON.parse(fs.readFileSync(location, 'utf8')) : fallback;
}

export default function Page() {
  const extra = load('app/catalog-extra.json', {});
  const groups = ['industrial', 'field', 'service']
    .flatMap((name) => load('../research_notes/' + name + '.json', []).map(group=>({...group,family:name})))
    .map((group) => ({
      ...group,
      tasks: [...group.tasks, ...(extra[group.sector + '|' + group.group] || [])],
    }));
  // Append workcells so existing saved application IDs keep their original ordering.
  groups.push({
    sector: 'Printing',
    robot: 'Gantry',
    group: 'Flatbed UV printing',
    tasks: ['Print a rigid display panel'],
    workflow:
      'Register the panel on the vacuum bed. Confirm flatness and carriage clearance, print successive bands and compare the cured graphic with the signed proof.',
    sensor: 'Bed vacuum switch, carriage encoder and media height sensor',
    stop: 'Pause the carriage and inhibit the UV source on lost vacuum. Inspect the panel before resuming the job.',
    metric: 'Accepted panels per staffed hour',
    parts: [
      'XY gantry and encoded print carriage',
      'Zoned vacuum table and registration stops',
      'Ink delivery, nozzle service and UV curing module',
      'Guarded enclosure and exhaust interface',
    ],
  });
  const profiles = ['china', 'world']
    .flatMap((name) => load('../research_notes/' + name + '.json', []).map(group=>({...group,family:name})))
    .filter((p, i) => i >= 13 || p.region === 'China');
  return <Studio groups={groups} profiles={profiles} sourcing={load('app/sourcing.json', [])} />;
}
