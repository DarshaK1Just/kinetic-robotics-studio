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
    .flatMap((name) => load('../research_notes/' + name + '.json', []))
    .map((group) => ({
      ...group,
      tasks: [...group.tasks, ...(extra[group.sector + '|' + group.group] || [])],
    }));
  const profiles = ['china', 'world']
    .flatMap((name) => load('../research_notes/' + name + '.json', []))
    .filter((p, i) => i >= 13 || p.region === 'China');
  return <Studio groups={groups} profiles={profiles} sourcing={load('app/sourcing.json', [])} />;
}
