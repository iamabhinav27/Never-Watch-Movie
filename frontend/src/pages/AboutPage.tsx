import { BotMessageSquare, Compass, Network, Sparkles } from "lucide-react";
import { CosmicParticleOrb } from "../components/CosmicParticleOrb";

const features = [
  {
    title: "Discover Your Next Movie",
    icon: Compass,
    color: "var(--nvm-cyan)",
    description: "Explore the catalog by title or describe what you feel like watching. Get personalized suggestions using your preferred genres, mood, story, language, and other movie preferences.",
  },
  {
    title: "Find My Movie",
    icon: Sparkles,
    color: "var(--nvm-accent-bright)",
    description: "A guided questionnaire turns your preferences into ranked movie suggestions, with explanations that show why each movie matches your choices.",
  },
  {
    title: "Movie Universe",
    icon: Network,
    color: "var(--nvm-magenta)",
    description: "Explore movies as a connected universe. Follow similarities between films, discover related titles, and understand the connections behind the recommendations.",
  },
  {
    title: "Nebula AI",
    icon: BotMessageSquare,
    color: "var(--nvm-cyan)",
    description: "Discover movies through natural-language conversation. Ask for suggestions, refine your search, compare titles, or find out why a particular movie was recommended.",
  },
];

export function AboutPage() {
  return (
    <div className="nvm-container nvm-section nvm-fade-up">
      <section
        aria-labelledby="about-project-title"
        style={{
          display: "grid",
          gridTemplateColumns: "repeat(auto-fit, minmax(min(100%, 300px), 1fr))",
          alignItems: "center",
          gap: 32,
          marginBottom: 42,
        }}
      >
        <div>
          <span className="nvm-kicker" style={{ marginBottom: 10 }}>
            <span className="nvm-kicker-dot" />
            About Never Watch Movie
          </span>
          <h1 id="about-project-title" className="nvm-h1" style={{ fontSize: "clamp(32px, 4.2vw, 56px)" }}>
            One movie. Endless possibilities.
          </h1>
          <p className="nvm-lede" style={{ marginTop: 16 }}>
            Never Watch Movie is an intelligent movie discovery project designed to make
            choosing your next film easier and more meaningful.
          </p>
          <p className="nvm-lede" style={{ marginTop: 12 }}>
            Instead of endlessly scrolling through lists, explore a connected universe of cinema,
            discover movies that match your interests, and understand why they are recommended.
            Our goal is to combine thoughtful recommendations, interactive exploration, and
            conversational discovery in one experience.
          </p>
        </div>
        <div style={{ display: "flex", justifyContent: "center", minWidth: 0, maxWidth: "100%", overflow: "hidden" }}>
          <CosmicParticleOrb size={280} seed={862} />
        </div>
      </section>

      <section aria-labelledby="about-features-title">
        <h2 id="about-features-title" className="nvm-h2" style={{ marginBottom: 18 }}>
          What you can discover
        </h2>
        <div style={{
          display: "grid",
          gridTemplateColumns: "repeat(auto-fit, minmax(min(100%, 260px), 1fr))",
          gap: 18,
        }}>
          {features.map(({ title, icon: Icon, color, description }) => (
            <article className="nvm-glass" key={title} style={{ padding: 22 }}>
              <Icon size={24} aria-hidden="true" style={{ color, marginBottom: 10 }} />
              <h3 className="nvm-h3">{title}</h3>
              <p style={{ color: "var(--nvm-soft)", fontSize: 14, marginTop: 8, lineHeight: 1.65 }}>
                {description}
              </p>
            </article>
          ))}
        </div>
      </section>
    </div>
  );
}
