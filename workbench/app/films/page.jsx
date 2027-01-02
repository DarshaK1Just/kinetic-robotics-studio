import { films } from './list';
import './films.css';

export const metadata = { title: 'Kinetic | Robot films', description: 'Blender-rendered robot scenes, each with its checks and limits.' };

export default function Films() {
  return (
    <main className="films">
      <a href="./">← Kinetic Robotics Studio</a>
      <h1>Robot films</h1>
      <p className="lead">
        Forty-one scenes rendered in Blender. They are visualisations with scripted motion, not footage of real machines, and none yet passes our
        photorealism check.
      </p>
      {films.map((f) => (
        <section key={f.id}>
          <h2>{f.title}</h2>
          <p>{f.task}</p>
          <video src={`./films-media/${f.id}.mp4`} poster={`./films-media/${f.id}-${f.stills[0]}.jpg`} autoPlay muted loop playsInline controls preload="metadata" />
          <div className="stills">
            {f.stills.map((s) => (
              <a key={s} href={`./films-media/${f.id}-${s}.jpg`}>
                <img src={`./films-media/${f.id}-${s}.jpg`} alt={`${f.title}, ${s.replace('_', ' ')} view`} loading="lazy" />
              </a>
            ))}
          </div>
          <dl>
            <dt>Checked</dt>
            <dd>{f.passed}</dd>
            <dt>Not there yet</dt>
            <dd>{f.open}</dd>
          </dl>
        </section>
      ))}
    </main>
  );
}
