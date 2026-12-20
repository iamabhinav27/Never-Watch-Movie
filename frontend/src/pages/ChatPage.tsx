import React from "react";
import { Link } from "react-router-dom";
import { ArrowUpRight, Film, MessageCircle, Network, Plus, Send, Sparkles, Wand2 } from "lucide-react";
import { useMovieApi } from "../context/ApiModeContext";
import { sendChat, type ChatMovie, type ChatResponse } from "../services/chatApi";
import { formatRating, formatRuntime, resolvePosterUrl } from "../utils/movieFormat";
import "./chat.css";

const suggestions = [
  "An animated adventure about friendship",
  "Movies like Finding Nemo",
  "Compare Finding Nemo vs Toy Story",
  "English sci-fi movie under two hours after 2015 rated 7.5",
];
const labels: Record<string, string> = {
  plot: "Plot semantics", genre: "Genre overlap", keywords: "Story keywords",
  director: "Director", cast: "Cast overlap", quality: "Movie quality",
  storyline: "Storyline relevance", mood: "Mood", favorite_movie: "Favorite movie",
};
type Message = { id: number; role: "user"; text: string } |
  { id: number; role: "assistant"; data: ChatResponse };

function ChatMovieCard({ movie, onSimilar, onExplain }: { movie: ChatMovie; onSimilar: (title: string) => void; onExplain?: (title: string) => void }) {
  const url = resolvePosterUrl(movie.poster_url);
  const [failed, setFailed] = React.useState<string | null>(null);
  return <article className="neb-chat-film">
    <Link className="neb-chat-poster" to={`/movie/${movie.movie_id}`}>
      {url && failed !== url
        ? <img src={url} alt={`${movie.title} poster`} onError={() => setFailed(url)} loading="lazy" />
        : <Film aria-label="Poster unavailable" size={28} />}
    </Link>
    <div className="neb-chat-film-body">
      <Link className="neb-chat-film-title" to={`/movie/${movie.movie_id}`}>{movie.title}</Link>
      <div className="neb-chat-meta">{movie.release_year ?? "Year N/A"} · {formatRuntime(movie.runtime)} · ★ {formatRating(movie.vote_average)}
        {typeof movie.score === "number" && <span className="neb-chat-score">{(movie.score * 100).toFixed(1)}% score</span>}
      </div>
      <div className="neb-chat-tags">{movie.genres?.slice(0, 3).map(g => <span key={g}>{g}</span>)}</div>
      {movie.overview && <p className="neb-chat-description">{movie.overview}</p>}
      <div className="neb-chat-film-actions">
        <Link to={`/movie/${movie.movie_id}`}>Details <ArrowUpRight size={13} /></Link>
        <Link to={`/universe/${movie.movie_id}`}><Network size={13} /> Universe</Link>
        <button type="button" onClick={() => onSimilar(`${movie.title}${movie.release_year ? ` (${movie.release_year})` : ""}`)}>Find similar</button>
        {onExplain && typeof movie.score === "number" && <button type="button" onClick={() => onExplain(`${movie.title}${movie.release_year ? ` (${movie.release_year})` : ""}`)}>Why this movie?</button>}
      </div>
      {movie.contributions && <details className="neb-chat-explain"><summary>Why this match?</summary>
        {Object.entries(movie.contributions).map(([key, value]) =>
          <div key={key} className="neb-chat-factor">
            <span>{labels[key] ?? key}</span><span>{(value.contribution * 100).toFixed(1)} pts</span>
            <progress max={1} value={Math.max(0, Math.min(1, value.score))} aria-label={labels[key] ?? key} />
          </div>)}
      </details>}
    </div>
  </article>;
}

function ResultMessage({ data, onSimilar, onExplain }: { data: ChatResponse; onSimilar: (title: string) => void; onExplain?: (title: string) => void }) {
  const preferences = data.preferences;
  const tags = preferences ? [
    ...preferences.genres, ...preferences.moods,
    ...preferences.languages.map(l => l.toUpperCase()),
    preferences.min_runtime != null ? `Min ${preferences.min_runtime} min` : null,
    preferences.max_runtime != null ? `Max ${preferences.max_runtime} min` : null,
    preferences.min_year != null ? `From ${preferences.min_year}` : null,
    preferences.max_year != null ? `Until ${preferences.max_year}` : null,
    preferences.min_rating != null ? `Rating ≥ ${preferences.min_rating}` : null,
  ].filter(Boolean) : [];
  return <>
    <p>{data.reply}</p>
    {tags.length > 0 && <div className="neb-chat-tags neb-chat-preferences">{tags.map((tag, i) => <span key={i}>{tag}</span>)}</div>}
    {data.source_movie && <Link className="neb-chat-source" to={`/movie/${data.source_movie.movie_id}`}>Based on {data.source_movie.title} <ArrowUpRight size={14}/></Link>}
    <div className="neb-chat-films">{data.results.map(movie => <ChatMovieCard key={movie.movie_id} movie={movie} onSimilar={onSimilar} onExplain={onExplain}/>)}</div>
    {data.explanation && <section className="neb-chat-breakdown">
      <h3>Semantic similarity <span>{(data.explanation.score * 100).toFixed(1)}%</span></h3>
      {Object.entries(data.explanation.components).map(([key, value]) => (
        <div className="neb-chat-factor" key={key}>
          <span>{labels[key] ?? key}</span><span>{(value.contribution * 100).toFixed(1)} pts</span>
          <progress max={1} value={Math.max(0, Math.min(1, value.score))} aria-label={labels[key] ?? key}/>
        </div>
      ))}
      <p className="neb-chat-meta">Bars show feature similarity; points show weighted contributions to the total score.</p>
    </section>}
  </>;
}

export function ChatPage() {
  const { baseUrl } = useMovieApi();
  const [messages, setMessages] = React.useState<Message[]>([]);
  const [draft, setDraft] = React.useState("");
  const [session, setSession] = React.useState<string | null>(null);
  const [refine, setRefine] = React.useState(false);
  const [pending, setPending] = React.useState(false);
  const [error, setError] = React.useState("");
  const [lastAttempt, setLastAttempt] = React.useState<{ text: string; followUp: boolean } | null>(null);
  const sequence = React.useRef(0);
  const active = React.useRef<AbortController | null>(null);
  const end = React.useRef<HTMLDivElement>(null);
  React.useEffect(() => () => active.current?.abort(), []);
  React.useEffect(() => { end.current?.scrollIntoView({ block: "nearest", behavior: "auto" }); }, [messages, pending, error]);

  async function ask(text: string, followUp = false, retry = false) {
    const message = text.trim();
    if (message.length < 3 || message.length > 1000 || active.current) return;
    const controller = new AbortController();
    active.current = controller;
    const timeout = window.setTimeout(() => controller.abort(), 90000);
    setError(""); setPending(true); setDraft(""); setRefine(false);
    setLastAttempt({ text: message, followUp });
    if (!retry) setMessages(old => [...old, { id: ++sequence.current, role: "user", text: message }]);
    try {
      const response = await sendChat(baseUrl, message, session, followUp, controller.signal);
      if (response.session_id) setSession(response.session_id);
      else if (!followUp) setSession(null);
      setMessages(old => [...old, { id: ++sequence.current, role: "assistant", data: response }]);
      setLastAttempt(null);
    } catch (e) {
      setError(controller.signal.aborted ? "The request took too long. Please retry." : e instanceof Error ? e.message : "Unable to reach Nebula AI.");
    } finally {
      window.clearTimeout(timeout);
      active.current = null;
      setPending(false);
    }
  }

  const recentSearch = [...messages].reverse().find(item => item.role === "assistant" &&
    (item.data.preferences != null || item.data.intent === "similar_movies"));

  function reset() {
    if (pending) return;
    setMessages([]); setDraft(""); setSession(null); setRefine(false); setError(""); setLastAttempt(null);
  }

  return <div className="nvm-container neb-chat-page">
    <header className="neb-chat-heading">
      <div className="neb-chat-brand"><div className="neb-chat-icon"><Sparkles size={25} /></div>
        <div><h1>Nebula AI</h1><p>Discover your next movie through conversation.</p></div></div>
      <button type="button" className="nvm-btn nvm-btn-outline" onClick={reset} disabled={pending}><Plus size={16}/> New chat</button>
    </header>
    <div className="neb-chat-shell">
      <aside className="neb-chat-sidebar">
        <h2>Try asking</h2>
        {suggestions.map(text => <button key={text} onClick={() => void ask(text)} disabled={pending} className="neb-chat-prompt"><MessageCircle size={15}/><span>{text}</span><ArrowUpRight size={14}/></button>)}
        <div className="neb-chat-side-note"><Wand2 size={18}/><p>Recommendations use the validated movie catalog and existing ML engine.</p></div>
      </aside>
      <section className="neb-chat-main" aria-label="Nebula AI conversation">
        <div className="neb-chat-thread" role="log" aria-live="polite">
          {messages.length === 0 && <div className="neb-chat-empty">
            <div className="neb-chat-orb"><Sparkles size={38}/></div>
            <h2>What do you feel like watching?</h2>
            <p>Describe a story, choose a genre, find similar movies, or compare two titles.</p>
            <div className="neb-chat-quick">{suggestions.slice(0, 3).map(text => <button className="neb-chat-prompt" key={text} disabled={pending} onClick={() => void ask(text)}>{text}<ArrowUpRight size={15}/></button>)}</div>
          </div>}
          {messages.map(item => item.role === "user" ? <div key={item.id} className="neb-chat-user">{item.text}</div> :
            <div key={item.id} className="neb-chat-answer"><div className="neb-chat-avatar"><Sparkles size={16}/></div><div className="neb-chat-answer-body"><strong>Nebula AI</strong><ResultMessage data={item.data} onSimilar={title => void ask(`Movies like ${title}`)} onExplain={!pending && session && recentSearch?.id === item.id ? title => void ask(`Why did you recommend ${title}?`) : undefined}/></div></div>)}
          {pending && <div className="neb-chat-answer"><div className="neb-chat-avatar"><Sparkles size={16}/></div><p className="neb-chat-thinking">Working on your request…</p></div>}
          {error && <div className="neb-chat-error" role="alert">{error} {lastAttempt && <button onClick={() => void ask(lastAttempt.text, lastAttempt.followUp, true)} disabled={pending}>Retry</button>}</div>}
          <div ref={end}/>
        </div>
        <form className="neb-chat-composer" onSubmit={e => { e.preventDefault(); void ask(draft, refine); }}>
          {session && <label className="neb-chat-refine"><input type="checkbox" checked={refine} onChange={e => setRefine(e.target.checked)} disabled={pending}/> Refine previous search</label>}
          <div className="neb-chat-input-row">
            <input aria-label="Message Nebula AI" value={draft} onChange={e => setDraft(e.target.value)} maxLength={1000} placeholder={refine ? "e.g. Under 90 minutes" : "Ask about movies…"} disabled={pending}/>
            <button className="nvm-btn nvm-btn-primary" aria-label="Send message" disabled={pending || draft.trim().length < 3} type="submit"><Send size={18}/><span>Send</span></button>
          </div>
          <p>Search context expires 30 minutes after the last search.</p>
        </form>
      </section>
    </div>
  </div>;
}
