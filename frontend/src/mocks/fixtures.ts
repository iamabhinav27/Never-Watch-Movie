import type {
  EdgeExplanation,
  ExpandGraphResponse,
  GraphEdgePayload,
  GraphNodePayload,
  InitialGraphResponse,
  Movie,
} from "../types/movie";

/**
 * Generates a crisp, deterministic SVG poster data-URI for mock mode so movie
 * cards and Cytoscape nodes always render sharp cinematic artwork offline.
 */
function makePosterSvg(
  title: string,
  year: number,
  genre: string,
  accentA: string,
  accentB: string
): string {
  const safeTitle = title
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .slice(0, 26);
  const safeGenre = genre.toUpperCase().replace(/&/g, "&amp;");
  const svg = `<svg xmlns="http://www.w3.org/2000/svg" width="342" height="513" viewBox="0 0 342 513">
  <defs>
    <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
      <stop offset="0%" stop-color="#07091e"/>
      <stop offset="55%" stop-color="${accentA}"/>
      <stop offset="100%" stop-color="#050614"/>
    </linearGradient>
    <radialGradient id="orb" cx="68%" cy="30%" r="55%">
      <stop offset="0%" stop-color="${accentB}" stop-opacity="0.85"/>
      <stop offset="60%" stop-color="${accentA}" stop-opacity="0.25"/>
      <stop offset="100%" stop-color="#050614" stop-opacity="0"/>
    </radialGradient>
  </defs>
  <rect width="342" height="513" fill="url(#bg)"/>
  <rect width="342" height="513" fill="url(#orb)"/>
  <circle cx="230" cy="160" r="118" fill="none" stroke="rgba(255,255,255,0.16)" stroke-width="1.2"/>
  <circle cx="230" cy="160" r="78" fill="none" stroke="rgba(255,255,255,0.22)" stroke-width="1.2" stroke-dasharray="4 6"/>
  <circle cx="110" cy="210" r="44" fill="${accentB}" fill-opacity="0.22"/>
  <rect x="24" y="28" width="108" height="24" rx="12" fill="rgba(6,7,24,0.68)" stroke="rgba(255,255,255,0.2)"/>
  <text x="78" y="44" text-anchor="middle" fill="#e5e7ff" font-family="system-ui,sans-serif" font-size="10" font-weight="700" letter-spacing="1.4">${safeGenre}</text>
  <text x="26" y="432" fill="#ffffff" font-family="system-ui,sans-serif" font-size="22" font-weight="800">${safeTitle}</text>
  <text x="26" y="464" fill="rgba(229,231,255,0.75)" font-family="monospace" font-size="13" letter-spacing="2">${year} · NEBULA ARCHIVE</text>
  <line x1="26" y1="482" x2="316" y2="482" stroke="rgba(255,255,255,0.18)" stroke-width="1"/>
</svg>`;
  return `data:image/svg+xml;utf8,${encodeURIComponent(svg)}`;
}

export interface MockMovieRecord extends Movie {
  moods: string[];
  keywords: string[];
  primary_genre: string;
}

export const CATALOG_GENRES = [
  "Action",
  "Adventure",
  "Animation",
  "Comedy",
  "Crime",
  "Documentary",
  "Drama",
  "Family",
  "Fantasy",
  "History",
  "Horror",
  "Music",
  "Mystery",
  "Romance",
  "Science Fiction",
  "Thriller",
] as const;

export const CATALOG_MOODS = [
  "Feel-good",
  "Thought-provoking",
  "Exciting",
  "Emotional",
  "Suspenseful",
  "Inspirational",
  "Relaxing",
] as const;

export const CATALOG_LANGUAGES = [
  { code: "en", label: "English" },
  { code: "hi", label: "Hindi" },
  { code: "ja", label: "Japanese" },
  { code: "ta", label: "Tamil" },
  { code: "fr", label: "French" },
  { code: "es", label: "Spanish" },
  { code: "ko", label: "Korean" },
] as const;

export const GENRE_COLORS: Record<string, string> = {
  action: "#ef4444",
  adventure: "#14b8a6",
  "science fiction": "#8b5cf6",
  comedy: "#eab308",
  drama: "#f97316",
  animation: "#ec4899",
  fantasy: "#06b6d4",
  mystery: "#64748b",
  family: "#22c55e",
  romance: "#db2777",
  thriller: "#a855f7",
};

export const MOCK_MOVIES: MockMovieRecord[] = [
  {
    movie_id: 557,
    title: "Spider-Man",
    original_title: "Spider-Man",
    overview:
      "After being bitten by a genetically altered spider at Oscorp, nerdy but endearing high school student Peter Parker is endowed with amazing powers to become the superhero known as Spider-Man.",
    genres: ["Action", "Science Fiction", "Adventure"],
    primary_genre: "Action",
    cast: ["Tobey Maguire", "Willem Dafoe", "Kirsten Dunst", "James Franco", "Cliff Robertson"],
    directors: ["Sam Raimi"],
    release_year: 2002,
    release_date: "2002-05-01",
    runtime: 121,
    original_language: "en",
    vote_average: 7.3,
    vote_count: 18600,
    weighted_rating: 7.26,
    poster_url: makePosterSvg("Spider-Man", 2002, "Action", "#4b1fd6", "#ff4fd2"),
    backdrop_path: null,
    tagline: "With great power comes great responsibility.",
    collection_id: 556,
    certification_in: ["UA7+"],
    certification_us: ["PG-13"],
    moods: ["Exciting", "Emotional", "Inspirational"],
    keywords: ["superhero", "spider bite", "new york city", "secret identity", "dual life"],
  },
  {
    movie_id: 558,
    title: "Spider-Man 2",
    original_title: "Spider-Man 2",
    overview:
      "Peter Parker is beset with troubles in his failing personal life as he battles a brilliant scientist named Otto Octavius who transforms into Doctor Octopus.",
    genres: ["Action", "Adventure", "Science Fiction"],
    primary_genre: "Action",
    cast: ["Tobey Maguire", "Kirsten Dunst", "Alfred Molina", "James Franco", "Rosemary Harris"],
    directors: ["Sam Raimi"],
    release_year: 2004,
    release_date: "2004-06-25",
    runtime: 127,
    original_language: "en",
    vote_average: 7.3,
    vote_count: 14900,
    weighted_rating: 7.24,
    poster_url: makePosterSvg("Spider-Man 2", 2004, "Action", "#6f3cff", "#ef4444"),
    backdrop_path: null,
    tagline: "There's a hero in all of us.",
    collection_id: 556,
    certification_in: ["UA7+"],
    certification_us: ["PG-13"],
    moods: ["Exciting", "Emotional", "Inspirational"],
    keywords: ["superhero", "dual identity", "scientist", "train rescue", "new york city"],
  },
  {
    movie_id: 324857,
    title: "Spider-Man: Into the Spider-Verse",
    original_title: "Spider-Man: Into the Spider-Verse",
    overview:
      "Struggling to find his place in the world while juggling school and family, Brooklyn teenager Miles Morales is unexpectedly bitten by a radioactive spider and discovers a multiverse of Spider-People.",
    genres: ["Animation", "Action", "Adventure", "Science Fiction"],
    primary_genre: "Animation",
    cast: ["Shameik Moore", "Jake Johnson", "Hailee Steinfeld", "Mahershala Ali", "Brian Tyree Henry"],
    directors: ["Bob Persichetti", "Peter Ramsey", "Rodney Rothman"],
    release_year: 2018,
    release_date: "2018-12-06",
    runtime: 117,
    original_language: "en",
    vote_average: 8.4,
    vote_count: 15400,
    weighted_rating: 8.31,
    poster_url: makePosterSvg("Into the Spider-Verse", 2018, "Animation", "#c04dff", "#7cd3ff"),
    backdrop_path: null,
    tagline: "More than one wears the mask.",
    collection_id: 573436,
    certification_in: ["U"],
    certification_us: ["PG"],
    moods: ["Exciting", "Feel-good", "Inspirational"],
    keywords: ["multiverse", "brooklyn", "superhero", "coming of age", "parallel universe"],
  },
  {
    movie_id: 32740,
    title: "Krrish",
    original_title: "Krrish",
    overview:
      "Krishna inherits extraordinary abilities from his father and travels to Singapore, where he must embrace his destiny as the masked hero Krrish to stop a ruthless scientist.",
    genres: ["Action", "Science Fiction", "Adventure"],
    primary_genre: "Action",
    cast: ["Hrithik Roshan", "Priyanka Chopra Jonas", "Rekha", "Naseeruddin Shah"],
    directors: ["Rakesh Roshan"],
    release_year: 2006,
    release_date: "2006-06-23",
    runtime: 175,
    original_language: "hi",
    vote_average: 6.4,
    vote_count: 340,
    weighted_rating: 6.32,
    poster_url: makePosterSvg("Krrish", 2006, "Action", "#2a118f", "#ff6f91"),
    backdrop_path: null,
    tagline: "Believe in the hero within.",
    collection_id: 89412,
    certification_in: ["U"],
    certification_us: [],
    moods: ["Exciting", "Emotional", "Inspirational"],
    keywords: ["superhero", "masked hero", "superhuman", "destiny"],
  },
  {
    movie_id: 204435,
    title: "Krrish 3",
    original_title: "Krrish 3",
    overview:
      "After defeating the villainous Dr. Siddhant Arya, Krishna must protect Earth from Kaal, a telekinetic genius creating a deadly army of mutants.",
    genres: ["Action", "Science Fiction", "Adventure"],
    primary_genre: "Action",
    cast: ["Hrithik Roshan", "Priyanka Chopra Jonas", "Vivek Oberoi", "Kangana Ranaut"],
    directors: ["Rakesh Roshan"],
    release_year: 2013,
    release_date: "2013-11-01",
    runtime: 152,
    original_language: "hi",
    vote_average: 5.9,
    vote_count: 240,
    weighted_rating: 5.98,
    poster_url: makePosterSvg("Krrish 3", 2013, "Action", "#4b1fd6", "#f97316"),
    backdrop_path: null,
    tagline: "A new era of heroes.",
    collection_id: 89412,
    certification_in: ["U"],
    certification_us: [],
    moods: ["Exciting", "Suspenseful"],
    keywords: ["superhero", "mutant", "scientist", "virus"],
  },
  {
    movie_id: 99861,
    title: "Avengers: Age of Ultron",
    original_title: "Avengers: Age of Ultron",
    overview:
      "When Tony Stark and Bruce Banner try to jump-start a dormant peacekeeping program called Ultron, things go horribly wrong and it's up to Earth's mightiest heroes to stop him.",
    genres: ["Action", "Adventure", "Science Fiction"],
    primary_genre: "Action",
    cast: ["Robert Downey Jr.", "Chris Hemsworth", "Mark Ruffalo", "Chris Evans", "Scarlett Johansson"],
    directors: ["Joss Whedon"],
    release_year: 2015,
    release_date: "2015-04-22",
    runtime: 141,
    original_language: "en",
    vote_average: 7.3,
    vote_count: 22800,
    weighted_rating: 7.28,
    poster_url: makePosterSvg("Avengers: Age of Ultron", 2015, "Action", "#3d6bff", "#ef4444"),
    backdrop_path: null,
    tagline: "A new age has come.",
    collection_id: 86311,
    certification_in: ["UA13+"],
    certification_us: ["PG-13"],
    moods: ["Exciting", "Suspenseful"],
    keywords: ["artificial intelligence", "superhero team", "sokovia", "marvel"],
  },
  {
    movie_id: 11411,
    title: "Superman IV: The Quest for Peace",
    original_title: "Superman IV: The Quest for Peace",
    overview:
      "With global nuclear tensions escalating, Superman decides to rid the world of nuclear weapons while Lex Luthor unleashes a solar-powered clone named Nuclear Man.",
    genres: ["Action", "Adventure", "Science Fiction"],
    primary_genre: "Action",
    cast: ["Christopher Reeve", "Gene Hackman", "Margot Kidder", "Jackie Cooper"],
    directors: ["Sidney J. Furie"],
    release_year: 1987,
    release_date: "1987-07-23",
    runtime: 90,
    original_language: "en",
    vote_average: 4.6,
    vote_count: 1150,
    weighted_rating: 5.02,
    poster_url: makePosterSvg("Superman IV", 1987, "Action", "#1e88ff", "#ef4444"),
    backdrop_path: null,
    tagline: "Nuclear power. Super power.",
    collection_id: 8537,
    certification_in: ["U"],
    certification_us: ["PG"],
    moods: ["Exciting"],
    keywords: ["superhero", "metropolis", "nuclear disarmament", "lex luthor"],
  },
  {
    movie_id: 41517,
    title: "Ra.One",
    original_title: "Ra.One",
    overview:
      "A video game designer builds an invincible virtual antagonist for his son, only for the AI villain to cross into the real world, forcing the hero G.One to follow.",
    genres: ["Adventure", "Action", "Science Fiction"],
    primary_genre: "Adventure",
    cast: ["Shah Rukh Khan", "Kareena Kapoor Khan", "Arjun Rampal", "Armaan Verma"],
    directors: ["Anubhav Sinha"],
    release_year: 2011,
    release_date: "2011-10-24",
    runtime: 156,
    original_language: "hi",
    vote_average: 5.6,
    vote_count: 390,
    weighted_rating: 5.75,
    poster_url: makePosterSvg("Ra.One", 2011, "Adventure", "#14b8a6", "#6f3cff"),
    backdrop_path: null,
    tagline: "Good vs Evil. Player vs Machine.",
    collection_id: null,
    certification_in: ["U"],
    certification_us: [],
    moods: ["Exciting", "Emotional"],
    keywords: ["video game", "virtual reality", "artificial intelligence", "superhero"],
  },
  {
    movie_id: 6593,
    title: "Godzilla vs. Mechagodzilla II",
    original_title: "ゴジラvsメカゴジラ",
    overview:
      "The United Nations builds an armored mechanical titan from future technology to defend Japan when Godzilla and Rodan awaken around an ancient egg.",
    genres: ["Action", "Adventure", "Science Fiction"],
    primary_genre: "Action",
    cast: ["Masahiro Takashima", "Ryoko Sano", "Megumi Odaka", "Akira Nakao"],
    directors: ["Takao Okawara"],
    release_year: 1993,
    release_date: "1993-12-11",
    runtime: 108,
    original_language: "ja",
    vote_average: 7.0,
    vote_count: 260,
    weighted_rating: 6.72,
    poster_url: makePosterSvg("Godzilla vs. Mechagodzilla II", 1993, "Action", "#ef4444", "#7cd3ff"),
    backdrop_path: null,
    tagline: "Titan against steel.",
    collection_id: 374511,
    certification_in: ["U"],
    certification_us: ["PG"],
    moods: ["Exciting", "Suspenseful"],
    keywords: ["kaiju", "mecha", "tokyo", "giant monster"],
  },
  {
    movie_id: 352618,
    title: "Shivam",
    original_title: "Shivam",
    overview:
      "A spirited young man steps up to protect his neighborhood and loved ones while unraveling a conspiracy driven by rival underworld bosses.",
    genres: ["Action", "Romance"],
    primary_genre: "Action",
    cast: ["Ram Pothineni", "Raashi Khanna", "Abhimanyu Singh"],
    directors: ["Srinivas Reddy"],
    release_year: 2015,
    release_date: "2015-10-02",
    runtime: 138,
    original_language: "ta",
    vote_average: 5.8,
    vote_count: 45,
    weighted_rating: 6.01,
    poster_url: makePosterSvg("Shivam", 2015, "Action", "#f97316", "#ff4fd2"),
    backdrop_path: null,
    tagline: null,
    collection_id: null,
    certification_in: ["U"],
    certification_us: [],
    moods: ["Exciting"],
    keywords: ["vigilante", "conspiracy", "romance"],
  },
  {
    movie_id: 86718,
    title: "7Aum Arivu",
    original_title: "ஏழாம் அறிவு",
    overview:
      "A genetic engineering student seeks to revive the ancient martial and medical mastery of Bodhidharma in his modern descendant to stop a foreign bioweapon threat.",
    genres: ["Action", "Science Fiction", "Thriller"],
    primary_genre: "Action",
    cast: ["Suriya", "Shruti Haasan", "Johnny Tri Nguyen"],
    directors: ["A. R. Murugadoss"],
    release_year: 2011,
    release_date: "2011-10-25",
    runtime: 160,
    original_language: "ta",
    vote_average: 6.7,
    vote_count: 140,
    weighted_rating: 6.51,
    poster_url: makePosterSvg("7Aum Arivu", 2011, "Action", "#8b5cf6", "#14b8a6"),
    backdrop_path: null,
    tagline: "Unlock the seventh sense.",
    collection_id: null,
    certification_in: ["U"],
    certification_us: [],
    moods: ["Exciting", "Thought-provoking", "Suspenseful"],
    keywords: ["dna", "martial arts", "genetic memory", "bioweapon"],
  },
  {
    movie_id: 315837,
    title: "Ghost in the Shell",
    original_title: "Ghost in the Shell",
    overview:
      "In the near future, Major is the first of her kind: a human saved from a terrible crash, who is cyber-enhanced to be a perfect soldier devoted to stopping the world's most dangerous criminals.",
    genres: ["Science Fiction", "Drama", "Action"],
    primary_genre: "Science Fiction",
    cast: ["Scarlett Johansson", "Pilou Asbæk", "Takeshi Kitano", "Juliette Binoche"],
    directors: ["Rupert Sanders"],
    release_year: 2017,
    release_date: "2017-03-29",
    runtime: 107,
    original_language: "en",
    vote_average: 6.1,
    vote_count: 8100,
    weighted_rating: 6.14,
    poster_url: makePosterSvg("Ghost in the Shell", 2017, "Science Fiction", "#8b5cf6", "#06b6d4"),
    backdrop_path: null,
    tagline: "What defines humanity?",
    collection_id: null,
    certification_in: ["UA13+"],
    certification_us: ["PG-13"],
    moods: ["Thought-provoking", "Suspenseful"],
    keywords: ["cyberpunk", "cyborg", "artificial intelligence", "memory"],
  },
  {
    movie_id: 38055,
    title: "Megamind",
    original_title: "Megamind",
    overview:
      "Bumbling supervillain Megamind finally defeats his nemesis Metro Man, only to realize life without a hero is meaningless—so he creates a new one who turns evil.",
    genres: ["Animation", "Action", "Comedy", "Family", "Science Fiction"],
    primary_genre: "Animation",
    cast: ["Will Ferrell", "Brad Pitt", "Tina Fey", "Jonah Hill", "David Cross"],
    directors: ["Tom McGrath"],
    release_year: 2010,
    release_date: "2010-10-28",
    runtime: 96,
    original_language: "en",
    vote_average: 7.0,
    vote_count: 6800,
    weighted_rating: 6.96,
    poster_url: makePosterSvg("Megamind", 2010, "Animation", "#3d6bff", "#ec4899"),
    backdrop_path: null,
    tagline: "His brain is off the chain.",
    collection_id: null,
    certification_in: ["U"],
    certification_us: ["PG"],
    moods: ["Feel-good", "Exciting"],
    keywords: ["supervillain", "redemption", "metro city", "superhero parody"],
  },
  {
    movie_id: 280064,
    title: "Sigaram Thodu",
    original_title: "சிகரம் தொடு",
    overview:
      "A young bank employee with aspirations of becoming a police officer teams up with his estranged father to uncover an ATM skimming syndicate.",
    genres: ["Action", "Thriller"],
    primary_genre: "Action",
    cast: ["Vikram Prabhu", "Monal Gajjar", "Sathyaraj"],
    directors: ["Gaurav Narayanan"],
    release_year: 2014,
    release_date: "2014-09-12",
    runtime: 135,
    original_language: "ta",
    vote_average: 6.1,
    vote_count: 35,
    weighted_rating: 6.12,
    poster_url: makePosterSvg("Sigaram Thodu", 2014, "Action", "#a855f7", "#ef4444"),
    backdrop_path: null,
    tagline: null,
    collection_id: null,
    certification_in: ["U"],
    certification_us: [],
    moods: ["Suspenseful", "Exciting"],
    keywords: ["cybercrime", "police", "father son"],
  },
  {
    movie_id: 11,
    title: "Star Wars",
    original_title: "Star Wars",
    overview:
      "Princess Leia is captured and held hostage by the evil Imperial forces in their effort to take over the galactic Empire. Venturesome Luke Skywalker and dashing captain Han Solo team together with the loveable robot duo R2-D2 and C-3PO to rescue the beautiful princess and restore peace and justice in the Empire.",
    genres: ["Adventure", "Action", "Science Fiction"],
    primary_genre: "Adventure",
    cast: ["Mark Hamill", "Harrison Ford", "Carrie Fisher", "Peter Cushing", "Alec Guinness"],
    directors: ["George Lucas"],
    release_year: 1977,
    release_date: "1977-05-25",
    runtime: 121,
    original_language: "en",
    vote_average: 8.207,
    vote_count: 23347,
    weighted_rating: 8.0621,
    poster_url: "https://image.tmdb.org/t/p/w342/fai0rspsNeJCS69wHNjOdWxcI7P.jpg",
    backdrop_path: "/zqkmTXzjkAgXmEWLRsY4UpTWCeo.jpg",
    tagline: "A long time ago in a galaxy far, far away...",
    collection_id: 10,
    certification_in: ["U"],
    certification_us: ["PG"],
    moods: ["Exciting", "Inspirational"],
    keywords: ["empire", "galaxy", "rebellion", "space opera", "android", "rescue mission"],
  },
  {
    movie_id: 12,
    title: "Finding Nemo",
    original_title: "Finding Nemo",
    overview:
      "Nemo, an adventurous young clownfish, is unexpectedly taken from his Great Barrier Reef home to a dentist's office aquarium. It's up to his worrisome father Marlin and a friendly but forgetful fish Dory to bring Nemo home -- meeting vegetarian sharks, surfer dude turtles, hypnotic jellyfish, hungry seagulls, and more along the way.",
    genres: ["Animation", "Family", "Adventure"],
    primary_genre: "Animation",
    cast: ["Albert Brooks", "Ellen DeGeneres", "Alexander Gould", "Willem Dafoe", "Geoffrey Rush"],
    directors: ["Andrew Stanton"],
    release_year: 2003,
    release_date: "2003-05-30",
    runtime: 100,
    original_language: "en",
    vote_average: 7.824,
    vote_count: 21370,
    weighted_rating: 7.7025,
    poster_url: "https://image.tmdb.org/t/p/w342/eHuGQ10FUzK1mdOY69wF5pGgEf5.jpg",
    backdrop_path: "/eCynaAOgYYiw5yN5lBwz3IxqvaW.jpg",
    tagline: "There are 3.7 trillion fish in the ocean. They're looking for one.",
    collection_id: 137697,
    certification_in: ["U"],
    certification_us: ["G"],
    moods: ["Feel-good", "Exciting", "Emotional"],
    keywords: ["fish", "ocean", "underwater", "father son reunion", "pixar"],
  },
  {
    movie_id: 127380,
    title: "Finding Dory",
    original_title: "Finding Dory",
    overview:
      "Dory is reunited with her friends Nemo and Marlin in the search for answers about her past. What can she remember? Who are her parents? And where did she learn to speak Whale?",
    genres: ["Adventure", "Animation", "Comedy", "Family"],
    primary_genre: "Adventure",
    cast: ["Ellen DeGeneres", "Albert Brooks", "Ed O'Neill", "Kaitlin Olson", "Hayden Rolence"],
    directors: ["Andrew Stanton"],
    release_year: 2016,
    release_date: "2016-06-16",
    runtime: 97,
    original_language: "en",
    vote_average: 7.0,
    vote_count: 11800,
    weighted_rating: 6.97,
    poster_url: makePosterSvg("Finding Dory", 2016, "Adventure", "#14b8a6", "#3d6bff"),
    backdrop_path: null,
    tagline: "An unforgettable journey she probably won't remember.",
    collection_id: 137697,
    certification_in: ["U"],
    certification_us: ["PG"],
    moods: ["Feel-good", "Emotional", "Relaxing"],
    keywords: ["ocean", "memory loss", "pixar", "aquarium", "family"],
  },
  {
    movie_id: 10681,
    title: "WALL·E",
    original_title: "WALL·E",
    overview:
      "In the distant future, a small waste-collecting robot inadvertently embarks on a space journey that will ultimately decide the fate of mankind.",
    genres: ["Animation", "Family", "Science Fiction"],
    primary_genre: "Animation",
    cast: ["Ben Burtt", "Elissa Knight", "Jeff Garlin", "Fred Willard", "Sigourney Weaver"],
    directors: ["Andrew Stanton"],
    release_year: 2008,
    release_date: "2008-06-22",
    runtime: 98,
    original_language: "en",
    vote_average: 8.1,
    vote_count: 18500,
    weighted_rating: 8.02,
    poster_url: makePosterSvg("WALL·E", 2008, "Animation", "#6f3cff", "#7cd3ff"),
    backdrop_path: null,
    tagline: "After 700 years of doing what he was built for, he'll discover what he was meant for.",
    collection_id: null,
    certification_in: ["U"],
    certification_us: ["G"],
    moods: ["Feel-good", "Thought-provoking", "Emotional"],
    keywords: ["robot", "space", "dystopia", "love", "pixar"],
  },
  {
    movie_id: 862,
    title: "Toy Story",
    original_title: "Toy Story",
    overview:
      "Led by Woody, Andy's toys live happily in his room until Andy's birthday brings Buzz Lightyear onto the scene. Afraid of losing his place in Andy's heart, Woody plots against Buzz.",
    genres: ["Animation", "Adventure", "Family", "Comedy"],
    primary_genre: "Family",
    cast: ["Tom Hanks", "Tim Allen", "Don Rickles", "Jim Varney", "Wallace Shawn"],
    directors: ["John Lasseter"],
    release_year: 1995,
    release_date: "1995-10-30",
    runtime: 81,
    original_language: "en",
    vote_average: 8.0,
    vote_count: 18100,
    weighted_rating: 7.93,
poster_url: "https://image.tmdb.org/t/p/w342/uXDfjJbdP4ijW5hWSBrPrlKpxab.jpg",    backdrop_path: null,
    tagline: "The adventure takes off!",
    collection_id: 10194,
    certification_in: ["U"],
    certification_us: ["G"],
    moods: ["Feel-good", "Exciting", "Relaxing"],
    keywords: ["toys", "friendship", "jealousy", "pixar", "rivalry"],
  },
  {
    movie_id: 863,
    title: "Toy Story 2",
    original_title: "Toy Story 2",
    overview:
      "Andy heads off to Cowboy Camp, leaving his toys to their own devices. Things shift into high gear when an obsessive toy collector kidnaps Woody, sending Buzz and friends on a daring rescue.",
    genres: ["Animation", "Comedy", "Family"],
    primary_genre: "Animation",
    cast: ["Tom Hanks", "Tim Allen", "Joan Cusack", "Kelsey Grammer"],
    directors: ["John Lasseter"],
    release_year: 1999,
    release_date: "1999-10-30",
    runtime: 92,
    original_language: "en",
    vote_average: 7.6,
    vote_count: 13700,
    weighted_rating: 7.55,
    poster_url: makePosterSvg("Toy Story 2", 1999, "Animation", "#eab308", "#ec4899"),
    backdrop_path: null,
    tagline: "The toys are back in town.",
    collection_id: 10194,
    certification_in: ["U"],
    certification_us: ["G"],
    moods: ["Feel-good", "Exciting", "Emotional"],
    keywords: ["toys", "rescue", "friendship", "pixar"],
  },
  {
    movie_id: 38757,
    title: "Tangled",
    original_title: "Tangled",
    overview:
      "When the kingdom's most wanted—and most charming—bandit Flynn Rider hides out in a mysterious tower, he's taken hostage by Rapunzel, a spirited teen with 70 feet of magical, golden hair.",
    genres: ["Animation", "Family"],
    primary_genre: "Animation",
    cast: ["Mandy Moore", "Zachary Levi", "Donna Murphy", "Ron Perlman"],
    directors: ["Nathan Greno", "Byron Howard"],
    release_year: 2010,
    release_date: "2010-11-24",
    runtime: 100,
    original_language: "en",
    vote_average: 7.6,
    vote_count: 11200,
    weighted_rating: 7.54,
    poster_url: makePosterSvg("Tangled", 2010, "Animation", "#c04dff", "#ffd23f"),
    backdrop_path: null,
    tagline: "They're taking adventure to new lengths.",
    collection_id: null,
    certification_in: ["U"],
    certification_us: ["PG"],
    moods: ["Feel-good", "Exciting", "Relaxing"],
    keywords: ["magic", "lanterns", "tower", "adventure", "princess"],
  },
  {
    movie_id: 166428,
    title: "How to Train Your Dragon: The Hidden World",
    original_title: "How to Train Your Dragon: The Hidden World",
    overview:
      "As Hiccup fulfills his dream of creating a peaceful dragon utopia, Toothless' discovery of an untamed, elusive mate draws the Night Fury away.",
    genres: ["Animation", "Family", "Adventure"],
    primary_genre: "Animation",
    cast: ["Jay Baruchel", "America Ferrera", "F. Murray Abraham", "Cate Blanchett"],
    directors: ["Dean DeBlois"],
    release_year: 2019,
    release_date: "2019-01-03",
    runtime: 104,
    original_language: "en",
    vote_average: 7.8,
    vote_count: 6400,
    weighted_rating: 7.68,
    poster_url: makePosterSvg("The Hidden World", 2019, "Animation", "#06b6d4", "#8f5bff"),
    backdrop_path: null,
    tagline: "The friendship of a lifetime.",
    collection_id: 89137,
    certification_in: ["U"],
    certification_us: ["PG"],
    moods: ["Emotional", "Exciting", "Feel-good"],
    keywords: ["dragon", "viking", "friendship", "hidden world"],
  },
  {
    movie_id: 211672,
    title: "Minions",
    original_title: "Minions",
    overview:
      "Minions Stuart, Kevin, and Bob are recruited by Scarlet Overkill, a supervillain who alongside her inventor husband Herb hatches a plot to take over the world.",
    genres: ["Family", "Animation", "Adventure", "Comedy"],
    primary_genre: "Family",
    cast: ["Sandra Bullock", "Jon Hamm", "Michael Keaton", "Allison Janney"],
    directors: ["Pierre Coffin", "Kyle Balda"],
    release_year: 2015,
    release_date: "2015-06-17",
    runtime: 91,
    original_language: "en",
    vote_average: 6.4,
    vote_count: 10400,
    weighted_rating: 6.42,
    poster_url: makePosterSvg("Minions", 2015, "Family", "#eab308", "#3d6bff"),
    backdrop_path: null,
    tagline: "Before Gru, they had a history of bad bosses.",
    collection_id: 86066,
    certification_in: ["U"],
    certification_us: ["PG"],
    moods: ["Feel-good", "Relaxing"],
    keywords: ["minion", "villain", "london", "comedy"],
  },
  {
    movie_id: 20453,
    title: "3 Idiots",
    original_title: "3 Idiots",
    overview:
      "Two friends are searching for their long lost companion. They revisit their college days and recall the memories of their friend who inspired them to think differently, even as the rest of the world called them idiots.",
    genres: ["Drama", "Comedy"],
    primary_genre: "Drama",
    cast: ["Aamir Khan", "R. Madhavan", "Sharman Joshi", "Kareena Kapoor Khan", "Boman Irani"],
    directors: ["Rajkumar Hirani"],
    release_year: 2009,
    release_date: "2009-12-23",
    runtime: 170,
    original_language: "hi",
    vote_average: 8.0,
    vote_count: 2350,
    weighted_rating: 7.82,
    poster_url: makePosterSvg("3 Idiots", 2009, "Drama", "#f97316", "#22c55e"),
    backdrop_path: null,
    tagline: "All is well.",
    collection_id: null,
    certification_in: ["UA13+"],
    certification_us: ["PG-13"],
    moods: ["Feel-good", "Inspirational", "Emotional", "Thought-provoking"],
    keywords: ["engineering", "college", "friendship", "education", "india"],
  },
  {
    movie_id: 671,
    title: "Harry Potter and the Philosopher's Stone",
    original_title: "Harry Potter and the Philosopher's Stone",
    overview:
      "Harry Potter has lived under the stairs at his aunt and uncle's house his whole life. But on his 11th birthday, he learns he's a powerful wizard—with a place waiting for him at Hogwarts.",
    genres: ["Adventure", "Fantasy"],
    primary_genre: "Fantasy",
    cast: ["Daniel Radcliffe", "Rupert Grint", "Emma Watson", "Richard Harris", "Maggie Smith"],
    directors: ["Chris Columbus"],
    release_year: 2001,
    release_date: "2001-11-16",
    runtime: 152,
    original_language: "en",
    vote_average: 7.9,
    vote_count: 27400,
    weighted_rating: 7.85,
    poster_url: makePosterSvg("Harry Potter", 2001, "Fantasy", "#06b6d4", "#6f3cff"),
    backdrop_path: null,
    tagline: "Let the magic begin.",
    collection_id: 1241,
    certification_in: ["U"],
    certification_us: ["PG"],
    moods: ["Exciting", "Feel-good", "Mystery"],
    keywords: ["magic", "wizard", "school", "friendship", "hogwarts"],
  },
  {
    movie_id: 129,
    title: "Spirited Away",
    original_title: "千と千尋の神隠し",
    overview:
      "A young girl, Chihiro, becomes trapped in a strange new world of spirits. When her parents undergo a mysterious transformation, she must call upon the courage she never knew she had to free her family.",
    genres: ["Animation", "Family", "Fantasy"],
    primary_genre: "Animation",
    cast: ["Rumi Hiiragi", "Miyu Irino", "Mari Natsuki", "Bunta Sugawara"],
    directors: ["Hayao Miyazaki"],
    release_year: 2001,
    release_date: "2001-07-20",
    runtime: 125,
    original_language: "ja",
    vote_average: 8.5,
    vote_count: 16400,
    weighted_rating: 8.42,
    poster_url: makePosterSvg("Spirited Away", 2001, "Animation", "#ec4899", "#06b6d4"),
    backdrop_path: null,
    tagline: null,
    collection_id: null,
    certification_in: ["U"],
    certification_us: ["PG"],
    moods: ["Thought-provoking", "Emotional", "Relaxing"],
    keywords: ["spirit world", "bathhouse", "coming of age", "magic", "studio ghibli"],
  },
  {
    movie_id: 157336,
    title: "Interstellar",
    original_title: "Interstellar",
    overview:
      "The adventures of a group of explorers who make use of a newly discovered wormhole to surpass the limitations on human space travel and conquer the vast distances involved in an interstellar voyage.",
    genres: ["Adventure", "Drama", "Science Fiction"],
    primary_genre: "Science Fiction",
    cast: ["Matthew McConaughey", "Anne Hathaway", "Jessica Chastain", "Michael Caine"],
    directors: ["Christopher Nolan"],
    release_year: 2014,
    release_date: "2014-11-05",
    runtime: 169,
    original_language: "en",
    vote_average: 8.4,
    vote_count: 35600,
    weighted_rating: 8.36,
    poster_url: makePosterSvg("Interstellar", 2014, "Science Fiction", "#6f3cff", "#7cd3ff"),
    backdrop_path: null,
    tagline: "Mankind was born on Earth. It was never meant to die here.",
    collection_id: null,
    certification_in: ["UA13+"],
    certification_us: ["PG-13"],
    moods: ["Thought-provoking", "Emotional", "Inspirational", "Suspenseful"],
    keywords: ["space travel", "wormhole", "black hole", "time dilation", "father daughter"],
  },
  {
    movie_id: 244786,
    title: "Spider-Man: Far From Home",
    original_title: "Spider-Man: Far From Home",
    overview:
      "Peter Parker and his friends go on a summer trip to Europe. However, they will hardly be able to rest—Peter will have to agree to help Nick Fury uncover the mystery of creatures that cause natural disasters.",
    genres: ["Action", "Adventure", "Science Fiction"],
    primary_genre: "Action",
    cast: ["Tom Holland", "Jake Gyllenhaal", "Zendaya", "Samuel L. Jackson"],
    directors: ["Jon Watts"],
    release_year: 2019,
    release_date: "2019-06-28",
    runtime: 129,
    original_language: "en",
    vote_average: 7.4,
    vote_count: 15500,
    weighted_rating: 7.36,
    poster_url: makePosterSvg("Far From Home", 2019, "Action", "#ef4444", "#8f5bff"),
    backdrop_path: null,
    tagline: "It's time to step up.",
    collection_id: 531241,
    certification_in: ["UA13+"],
    certification_us: ["PG-13"],
    moods: ["Exciting", "Feel-good"],
    keywords: ["superhero", "europe", "illusion", "marvel"],
  },
  {
    movie_id: 105864,
    title: "The Good Dinosaur",
    original_title: "The Good Dinosaur",
    overview:
      "An epic journey into the world of dinosaurs where an Apatosaurus named Arlo makes an unlikely human friend while traveling through a harsh and mysterious landscape.",
    genres: ["Adventure", "Animation", "Family"],
    primary_genre: "Adventure",
    cast: ["Raymond Ochoa", "Jack Bright", "Sam Elliott", "Anna Paquin"],
    directors: ["Peter Sohn"],
    release_year: 2015,
    release_date: "2015-11-14",
    runtime: 93,
    original_language: "en",
    vote_average: 6.7,
    vote_count: 5400,
    weighted_rating: 6.68,
    poster_url: null, // Intentionally null to showcase graceful missing-poster fallback
    backdrop_path: null,
    tagline: "Little arms with big attitude.",
    collection_id: null,
    certification_in: ["U"],
    certification_us: ["PG"],
    moods: ["Emotional", "Feel-good", "Inspirational"],
    keywords: ["dinosaur", "friendship", "survival", "pixar"],
  },
];

export const MOCK_MOVIE_BY_ID = new Map<number, MockMovieRecord>(
  MOCK_MOVIES.map((m) => [m.movie_id, m])
);

const BASE_GRAPH_WEIGHTS = {
  plot: 0.25,
  genre: 0.2,
  keywords: 0.2,
  director: 0.2,
  cast: 0.15,
};

export function buildExplanation(
  a: MockMovieRecord,
  b: MockMovieRecord
): EdgeExplanation {
  const sameCollection =
    a.collection_id !== null &&
    a.collection_id !== undefined &&
    a.collection_id === b.collection_id;
  const genreSetA = new Set(a.genres.map((g) => g.toLowerCase()));
  const genreSetB = new Set(b.genres.map((g) => g.toLowerCase()));
  const genreUnion = new Set([...genreSetA, ...genreSetB]);
  const genreInter = [...genreSetA].filter((g) => genreSetB.has(g)).length;
  const genreSim = genreUnion.size ? genreInter / genreUnion.size : 0;

  const kwA = new Set(a.keywords);
  const kwB = new Set(b.keywords);
  const kwUnion = new Set([...kwA, ...kwB]);
  const kwInter = [...kwA].filter((k) => kwB.has(k)).length;
  const kwSim = kwUnion.size ? kwInter / kwUnion.size : 0;

  const dirA = new Set(a.directors);
  const dirSim = b.directors.some((d) => dirA.has(d)) ? 1 : 0;

  const castA = new Set(a.cast);
  const castUnion = new Set([...a.cast, ...b.cast]);
  const castInter = b.cast.filter((c) => castA.has(c)).length;
  const castSim = castUnion.size ? castInter / castUnion.size : 0;

  const moodA = new Set(a.moods);
  const moodOverlap = b.moods.filter((m) => moodA.has(m)).length;
  const plotSim = Math.min(
    0.85,
    0.18 + genreSim * 0.28 + kwSim * 0.24 + moodOverlap * 0.08 + (sameCollection ? 0.16 : 0)
  );

  const sims = {
    plot: plotSim,
    genre: genreSim,
    keywords: kwSim,
    director: dirSim,
    cast: castSim,
  };

  const avail = {
    plot: Boolean(a.overview && b.overview),
    genre: a.genres.length > 0 && b.genres.length > 0,
    keywords: a.keywords.length > 0 && b.keywords.length > 0,
    director: a.directors.length > 0 && b.directors.length > 0,
    cast: a.cast.length > 0 && b.cast.length > 0,
  };

  const den = (Object.keys(BASE_GRAPH_WEIGHTS) as Array<keyof typeof BASE_GRAPH_WEIGHTS>).reduce(
    (sum, key) => sum + (avail[key] ? BASE_GRAPH_WEIGHTS[key] : 0),
    0
  );

  const components = {
    plot: {
      similarity: sims.plot,
      effective_weight: den && avail.plot ? (0.8 * BASE_GRAPH_WEIGHTS.plot) / den : 0,
      contribution: 0,
    },
    genre: {
      similarity: sims.genre,
      effective_weight: den && avail.genre ? (0.8 * BASE_GRAPH_WEIGHTS.genre) / den : 0,
      contribution: 0,
    },
    keywords: {
      similarity: sims.keywords,
      effective_weight: den && avail.keywords ? (0.8 * BASE_GRAPH_WEIGHTS.keywords) / den : 0,
      contribution: 0,
    },
    director: {
      similarity: sims.director,
      effective_weight: den && avail.director ? (0.8 * BASE_GRAPH_WEIGHTS.director) / den : 0,
      contribution: 0,
    },
    cast: {
      similarity: sims.cast,
      effective_weight: den && avail.cast ? (0.8 * BASE_GRAPH_WEIGHTS.cast) / den : 0,
      contribution: 0,
    },
    collection: {
      similarity: sameCollection ? 1 : 0,
      effective_weight: 0.2,
      contribution: sameCollection ? 0.2 : 0,
    },
  };

  (Object.keys(components) as Array<keyof typeof components>).forEach((k) => {
    components[k].contribution = components[k].similarity * components[k].effective_weight;
  });

  const score = (Object.keys(components) as Array<keyof typeof components>).reduce(
    (sum, k) => sum + components[k].contribution,
    0
  );

  return { score, components };
}

// Exact reviewed Stage 5 snapshot for Spider-Man (#557) from backend outputs/graphs/graph_data_557.json
export const SPIDER_MAN_INITIAL_GRAPH: InitialGraphResponse = {
  schema_version: 1,
  seed_id: 557,
  nodes: [
    { id: 557, label: "Spider-Man", genre: "Action", color: "#2563eb", depth: 0 },
    { id: 558, label: "Spider-Man 2", genre: "Action", color: "#ef4444", depth: 1 },
    { id: 32740, label: "Krrish", genre: "Action", color: "#ef4444", depth: 1 },
    { id: 204435, label: "Krrish 3", genre: "Action", color: "#ef4444", depth: 1 },
    { id: 324857, label: "Spider-Man: Into the Spider-Verse", genre: "Animation", color: "#ec4899", depth: 1 },
    { id: 11411, label: "Superman IV: The Quest for Peace", genre: "Action", color: "#ef4444", depth: 1 },
    { id: 99861, label: "Avengers: Age of Ultron", genre: "Action", color: "#ef4444", depth: 1 },
    { id: 41517, label: "Ra.One", genre: "Adventure", color: "#14b8a6", depth: 2 },
    { id: 6593, label: "Godzilla vs. Mechagodzilla II", genre: "Action", color: "#ef4444", depth: 2 },
    { id: 352618, label: "Shivam", genre: "Action", color: "#ef4444", depth: 2 },
    { id: 86718, label: "7Aum Arivu", genre: "Action", color: "#ef4444", depth: 2 },
    { id: 315837, label: "Ghost in the Shell", genre: "Science Fiction", color: "#8b5cf6", depth: 2 },
    { id: 38055, label: "Megamind", genre: "Animation", color: "#ec4899", depth: 2 },
    { id: 280064, label: "Sigaram Thodu", genre: "Action", color: "#ef4444", depth: 3 },
  ],
  edges: [
    {
      from: 557,
      to: 558,
      score: 0.6832815187808592,
      explanation: {
        score: 0.6832815187808592,
        components: {
          plot: { similarity: 0.7013342976570129, effective_weight: 0.2, contribution: 0.14026685953140258 },
          genre: { similarity: 0.6666666666666666, effective_weight: 0.16, contribution: 0.10666666666666669 },
          keywords: { similarity: 0.15574638221386547, effective_weight: 0.16, contribution: 0.02491942115421848 },
          director: { similarity: 1.0, effective_weight: 0.16, contribution: 0.16 },
          cast: { similarity: 0.42857142857142855, effective_weight: 0.12, contribution: 0.05142857142857142 },
          collection: { similarity: 1.0, effective_weight: 0.2, contribution: 0.2 },
        },
      },
    },
    {
      from: 557,
      to: 32740,
      score: 0.235787168719918,
      explanation: {
        score: 0.23578716871991806,
        components: {
          plot: { similarity: 0.34229782223701477, effective_weight: 0.2, contribution: 0.06845956444740296 },
          genre: { similarity: 1.0, effective_weight: 0.16, contribution: 0.16 },
          keywords: { similarity: 0.04579752670321914, effective_weight: 0.16, contribution: 0.007327604272515064 },
          director: { similarity: 0.0, effective_weight: 0.16, contribution: 0.0 },
          cast: { similarity: 0.0, effective_weight: 0.12, contribution: 0.0 },
          collection: { similarity: 0.0, effective_weight: 0.2, contribution: 0.0 },
        },
      },
    },
    {
      from: 557,
      to: 204435,
      score: 0.22287207048367064,
      explanation: {
        score: 0.2228720704836707,
        components: {
          plot: { similarity: 0.24924036860466003, effective_weight: 0.2, contribution: 0.04984807372093201 },
          genre: { similarity: 1.0, effective_weight: 0.16, contribution: 0.16 },
          keywords: { similarity: 0.08139997976711649, effective_weight: 0.16, contribution: 0.01302399676273864 },
          director: { similarity: 0.0, effective_weight: 0.16, contribution: 0.0 },
          cast: { similarity: 0.0, effective_weight: 0.12, contribution: 0.0 },
          collection: { similarity: 0.0, effective_weight: 0.2, contribution: 0.0 },
        },
      },
    },
    {
      from: 557,
      to: 324857,
      score: 0.19704340391563255,
      explanation: {
        score: 0.19704340391563255,
        components: {
          plot: { similarity: 0.520387589931488, effective_weight: 0.2, contribution: 0.10407751798629761 },
          genre: { similarity: 0.5, effective_weight: 0.16, contribution: 0.08 },
          keywords: { similarity: 0.0810367870583433, effective_weight: 0.16, contribution: 0.01296588592933493 },
          director: { similarity: 0.0, effective_weight: 0.16, contribution: 0.0 },
          cast: { similarity: 0.0, effective_weight: 0.12, contribution: 0.0 },
          collection: { similarity: 0.0, effective_weight: 0.2, contribution: 0.0 },
        },
      },
    },
    {
      from: 557,
      to: 11411,
      score: 0.1911814386261651,
      explanation: {
        score: 0.19118143862616513,
        components: {
          plot: { similarity: 0.3879314064979553, effective_weight: 0.2, contribution: 0.07758628129959107 },
          genre: { similarity: 0.6666666666666666, effective_weight: 0.16, contribution: 0.10666666666666669 },
          keywords: { similarity: 0.04330306662442112, effective_weight: 0.16, contribution: 0.00692849065990738 },
          director: { similarity: 0.0, effective_weight: 0.16, contribution: 0.0 },
          cast: { similarity: 0.0, effective_weight: 0.12, contribution: 0.0 },
          collection: { similarity: 0.0, effective_weight: 0.2, contribution: 0.0 },
        },
      },
    },
    {
      from: 557,
      to: 99861,
      score: 0.18433568204906037,
      explanation: {
        score: 0.18433568204906037,
        components: {
          plot: { similarity: 0.31824925541877747, effective_weight: 0.2, contribution: 0.0636498510837555 },
          genre: { similarity: 0.6666666666666666, effective_weight: 0.16, contribution: 0.10666666666666669 },
          keywords: { similarity: 0.08761977686648864, effective_weight: 0.16, contribution: 0.014019164298638186 },
          director: { similarity: 0.0, effective_weight: 0.16, contribution: 0.0 },
          cast: { similarity: 0.0, effective_weight: 0.12, contribution: 0.0 },
          collection: { similarity: 0.0, effective_weight: 0.2, contribution: 0.0 },
        },
      },
    },
    {
      from: 558,
      to: 41517,
      score: 0.22707612954824077,
      explanation: {
        score: 0.2270761295482408,
        components: {
          plot: { similarity: 0.30777060985565186, effective_weight: 0.2, contribution: 0.061554121971130374 },
          genre: { similarity: 1.0, effective_weight: 0.16, contribution: 0.16 },
          keywords: { similarity: 0.03451254735693998, effective_weight: 0.16, contribution: 0.005522007577110398 },
          director: { similarity: 0.0, effective_weight: 0.16, contribution: 0.0 },
          cast: { similarity: 0.0, effective_weight: 0.12, contribution: 0.0 },
          collection: { similarity: 0.0, effective_weight: 0.2, contribution: 0.0 },
        },
      },
    },
    {
      from: 558,
      to: 6593,
      score: 0.18564114928245545,
      explanation: {
        score: 0.18564114928245548,
        components: {
          plot: { similarity: 0.12820574641227722, effective_weight: 0.2, contribution: 0.025641149282455446 },
          genre: { similarity: 1.0, effective_weight: 0.16, contribution: 0.16 },
          keywords: { similarity: 0.0, effective_weight: 0.16, contribution: 0.0 },
          director: { similarity: 0.0, effective_weight: 0.16, contribution: 0.0 },
          cast: { similarity: 0.0, effective_weight: 0.12, contribution: 0.0 },
          collection: { similarity: 0.0, effective_weight: 0.2, contribution: 0.0 },
        },
      },
    },
    {
      from: 32740,
      to: 352618,
      score: 0.18759606629610062,
      explanation: {
        score: 0.18759606629610065,
        components: {
          plot: { similarity: 0.35038426518440247, effective_weight: 0.25, contribution: 0.08759606629610062 },
          genre: { similarity: 0.5, effective_weight: 0.2, contribution: 0.1 },
          keywords: { similarity: 0.0, effective_weight: 0.0, contribution: 0.0 },
          director: { similarity: 0.0, effective_weight: 0.2, contribution: 0.0 },
          cast: { similarity: 0.0, effective_weight: 0.15, contribution: 0.0 },
          collection: { similarity: 0.0, effective_weight: 0.2, contribution: 0.0 },
        },
      },
    },
    {
      from: 32740,
      to: 86718,
      score: 0.15345196763674418,
      explanation: {
        score: 0.1534519676367442,
        components: {
          plot: { similarity: 0.23392650485038757, effective_weight: 0.2, contribution: 0.04678530097007752 },
          genre: { similarity: 0.6666666666666666, effective_weight: 0.16, contribution: 0.10666666666666669 },
          keywords: { similarity: 0.0, effective_weight: 0.16, contribution: 0.0 },
          director: { similarity: 0.0, effective_weight: 0.16, contribution: 0.0 },
          cast: { similarity: 0.0, effective_weight: 0.12, contribution: 0.0 },
          collection: { similarity: 0.0, effective_weight: 0.2, contribution: 0.0 },
        },
      },
    },
    {
      from: 204435,
      to: 315837,
      score: 0.1642627779642741,
      explanation: {
        score: 0.1642627779642741,
        components: {
          plot: { similarity: 0.2879805564880371, effective_weight: 0.2, contribution: 0.05759611129760742 },
          genre: { similarity: 0.6666666666666666, effective_weight: 0.16, contribution: 0.10666666666666669 },
          keywords: { similarity: 0.0, effective_weight: 0.16, contribution: 0.0 },
          director: { similarity: 0.0, effective_weight: 0.16, contribution: 0.0 },
          cast: { similarity: 0.0, effective_weight: 0.12, contribution: 0.0 },
          collection: { similarity: 0.0, effective_weight: 0.2, contribution: 0.0 },
        },
      },
    },
    {
      from: 38055,
      to: 324857,
      score: 0.1644980586065648,
      explanation: {
        score: 0.1644980586065648,
        components: {
          plot: { similarity: 0.3636667728424072, effective_weight: 0.2, contribution: 0.07273335456848144 },
          genre: { similarity: 0.5, effective_weight: 0.16, contribution: 0.08 },
          keywords: { similarity: 0.07352940023802082, effective_weight: 0.16, contribution: 0.011764704038083334 },
          director: { similarity: 0.0, effective_weight: 0.16, contribution: 0.0 },
          cast: { similarity: 0.0, effective_weight: 0.12, contribution: 0.0 },
          collection: { similarity: 0.0, effective_weight: 0.2, contribution: 0.0 },
        },
      },
    },
    {
      from: 280064,
      to: 352618,
      score: 0.26878075003623964,
      explanation: {
        score: 0.2687807500362397,
        components: {
          plot: { similarity: 0.2751230001449585, effective_weight: 0.25, contribution: 0.06878075003623962 },
          genre: { similarity: 1.0, effective_weight: 0.2, contribution: 0.2 },
          keywords: { similarity: 0.0, effective_weight: 0.0, contribution: 0.0 },
          director: { similarity: 0.0, effective_weight: 0.2, contribution: 0.0 },
          cast: { similarity: 0.0, effective_weight: 0.15, contribution: 0.0 },
          collection: { similarity: 0.0, effective_weight: 0.2, contribution: 0.0 },
        },
      },
    },
    {
      from: 32740,
      to: 204435,
      score: 0.683246369314559,
      explanation: {
        score: 0.683246369314559,
        components: {
          plot: { similarity: 0.5589280128479004, effective_weight: 0.2, contribution: 0.11178560256958009 },
          genre: { similarity: 1.0, effective_weight: 0.16, contribution: 0.16 },
          keywords: { similarity: 0.13412979215611714, effective_weight: 0.16, contribution: 0.021460766744978748 },
          director: { similarity: 1.0, effective_weight: 0.16, contribution: 0.16 },
          cast: { similarity: 0.25, effective_weight: 0.12, contribution: 0.03 },
          collection: { similarity: 1.0, effective_weight: 0.2, contribution: 0.2 },
        },
      },
    },
    {
      from: 558,
      to: 11411,
      score: 0.2539552325984055,
      explanation: {
        score: 0.2539552325984055,
        components: {
          plot: { similarity: 0.4164401888847351, effective_weight: 0.2, contribution: 0.08328803777694703 },
          genre: { similarity: 1.0, effective_weight: 0.16, contribution: 0.16 },
          keywords: { similarity: 0.06666996763411526, effective_weight: 0.16, contribution: 0.010667194821458443 },
          director: { similarity: 0.0, effective_weight: 0.16, contribution: 0.0 },
          cast: { similarity: 0.0, effective_weight: 0.12, contribution: 0.0 },
          collection: { similarity: 0.0, effective_weight: 0.2, contribution: 0.0 },
        },
      },
    },
    {
      from: 11411,
      to: 99861,
      score: 0.2525036848552899,
      explanation: {
        score: 0.25250368485528996,
        components: {
          plot: { similarity: 0.3864670991897583, effective_weight: 0.2, contribution: 0.07729341983795167 },
          genre: { similarity: 1.0, effective_weight: 0.16, contribution: 0.16 },
          keywords: { similarity: 0.09506415635836413, effective_weight: 0.16, contribution: 0.015210265017338263 },
          director: { similarity: 0.0, effective_weight: 0.16, contribution: 0.0 },
          cast: { similarity: 0.0, effective_weight: 0.12, contribution: 0.0 },
          collection: { similarity: 0.0, effective_weight: 0.2, contribution: 0.0 },
        },
      },
    },
  ],
  scoring: {
    base_weights: BASE_GRAPH_WEIGHTS,
    base_weight: 0.8,
    collection_weight: 0.2,
    note: "Experimental similarity, not prediction accuracy",
  },
};

export function buildDynamicMockGraph(seedId: number): InitialGraphResponse {
  if (seedId === 557) {
    return SPIDER_MAN_INITIAL_GRAPH;
  }

  const seed = MOCK_MOVIE_BY_ID.get(seedId) ?? MOCK_MOVIES[0];
  const scored = MOCK_MOVIES.filter((m) => m.movie_id !== seed.movie_id)
    .map((m) => ({ movie: m, exp: buildExplanation(seed, m) }))
    .sort((a, b) => b.exp.score - a.exp.score);

  const depth1 = scored.slice(0, 6);
  const used = new Set<number>([seed.movie_id, ...depth1.map((d) => d.movie.movie_id)]);

  const nodes: GraphNodePayload[] = [
    {
      id: seed.movie_id,
      label: seed.title,
      genre: seed.primary_genre,
      color: "#2563eb",
      depth: 0,
    },
    ...depth1.map((d) => ({
      id: d.movie.movie_id,
      label: d.movie.title,
      genre: d.movie.primary_genre,
      color: GENRE_COLORS[d.movie.primary_genre.toLowerCase()] ?? "#94a3b8",
      depth: 1,
    })),
  ];

  const edges: GraphEdgePayload[] = depth1.map((d) => ({
    from: seed.movie_id,
    to: d.movie.movie_id,
    score: d.exp.score,
    explanation: d.exp,
  }));

  // Depth 2 branches (up to 2 per depth-1 movie, max 14 total initial nodes)
  for (const parent of depth1) {
    if (nodes.length >= 15) break;
    const children = MOCK_MOVIES.filter((m) => !used.has(m.movie_id))
      .map((m) => ({ movie: m, exp: buildExplanation(parent.movie, m) }))
      .sort((a, b) => b.exp.score - a.exp.score)
      .slice(0, 2);

    for (const child of children) {
      if (nodes.length >= 15) break;
      used.add(child.movie.movie_id);
      nodes.push({
        id: child.movie.movie_id,
        label: child.movie.title,
        genre: child.movie.primary_genre,
        color: GENRE_COLORS[child.movie.primary_genre.toLowerCase()] ?? "#94a3b8",
        depth: 2,
      });
      edges.push({
        from: parent.movie.movie_id,
        to: child.movie.movie_id,
        score: child.exp.score,
        explanation: child.exp,
      });
    }
  }

  // Add up to 3 non-seed cross-links
  const nonSeed = nodes.filter((n) => n.id !== seed.movie_id);
  const edgeKeys = new Set(edges.map((e) => `${Math.min(e.from, e.to)}:${Math.max(e.from, e.to)}`));
  let crossCount = 0;
  for (let i = 0; i < nonSeed.length && crossCount < 3; i++) {
    for (let j = i + 1; j < nonSeed.length && crossCount < 3; j++) {
      const a = MOCK_MOVIE_BY_ID.get(nonSeed[i].id);
      const b = MOCK_MOVIE_BY_ID.get(nonSeed[j].id);
      if (!a || !b) continue;
      const key = `${Math.min(a.movie_id, b.movie_id)}:${Math.max(a.movie_id, b.movie_id)}`;
      if (edgeKeys.has(key)) continue;
      const exp = buildExplanation(a, b);
      if (exp.score >= 0.22) {
        edgeKeys.add(key);
        edges.push({ from: a.movie_id, to: b.movie_id, score: exp.score, explanation: exp });
        crossCount++;
      }
    }
  }

  return {
    schema_version: 1,
    seed_id: seed.movie_id,
    nodes,
    edges,
    scoring: {
      base_weights: BASE_GRAPH_WEIGHTS,
      base_weight: 0.8,
      collection_weight: 0.2,
      note: "Experimental similarity, not prediction accuracy",
    },
  };
}

export function buildMockExpansion(
  sourceId: number,
  seedId: number,
  visibleIds: number[]
): ExpandGraphResponse {
  // Backend rule: seed node never expands
  if (sourceId === seedId) {
    return { source_id: sourceId, nodes: [], edges: [] };
  }
  const sourceMovie = MOCK_MOVIE_BY_ID.get(sourceId);
  if (!sourceMovie) {
    return { source_id: sourceId, nodes: [], edges: [] };
  }
  const visible = new Set(visibleIds);
  if (visible.size >= 100) {
    return { source_id: sourceId, nodes: [], edges: [] };
  }

  const candidates = MOCK_MOVIES.filter((m) => !visible.has(m.movie_id) && m.movie_id !== seedId)
    .map((m) => ({ movie: m, exp: buildExplanation(sourceMovie, m) }))
    .filter((item) => item.exp.score >= 0.15)
    .sort((a, b) => b.exp.score - a.exp.score)
    .slice(0, Math.min(4, 100 - visible.size));

  const nodes: GraphNodePayload[] = candidates.map((c) => ({
    id: c.movie.movie_id,
    label: c.movie.title,
    genre: c.movie.primary_genre,
    color: GENRE_COLORS[c.movie.primary_genre.toLowerCase()] ?? "#94a3b8",
  }));

  const edges: GraphEdgePayload[] = candidates.map((c) => ({
    from: sourceId,
    to: c.movie.movie_id,
    score: c.exp.score,
    explanation: c.exp,
  }));

  return {
    source_id: sourceId,
    nodes,
    edges,
  };
}
