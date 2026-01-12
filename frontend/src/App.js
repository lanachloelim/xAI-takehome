import React, { useState, useEffect, useCallback } from 'react';
import { Search, Filter, TrendingUp, Clock, Heart, Repeat2, MessageCircle, Eye, User, CheckCircle, Loader2, Database, Sparkles, X, ChevronDown, ExternalLink } from 'lucide-react';
import { searchPosts, getStats, seedDatabase, scrapeAccount } from './api';
import { formatDistanceToNow } from 'date-fns';

function App() {
  const [query, setQuery] = useState('');
  const [results, setResults] = useState(null);
  const [loading, setLoading] = useState(false);
  const [stats, setStats] = useState(null);
  const [error, setError] = useState(null);
  const [showFilters, setShowFilters] = useState(false);
  const [seeding, setSeeding] = useState(false);
  
  // Filters
  const [sortBy, setSortBy] = useState('relevance');
  const [sentiment, setSentiment] = useState('any');
  const [dateRange, setDateRange] = useState('any');
  const [minLikes, setMinLikes] = useState('');

  useEffect(() => {
    loadStats();
  }, []);

  const loadStats = async () => {
    try {
      const data = await getStats();
      setStats(data);
    } catch (err) {
      console.error('Failed to load stats:', err);
    }
  };

  const handleSearch = useCallback(async (e) => {
    if (e) e.preventDefault();
    if (!query.trim()) return;

    setLoading(true);
    setError(null);

    try {
      const filters = {};
      if (sentiment !== 'any') filters.sentiment = sentiment;
      if (dateRange !== 'any') filters.date_range = dateRange;
      if (minLikes) filters.min_likes = parseInt(minLikes);

      const data = await searchPosts(query, filters, sortBy);
      setResults(data);
    } catch (err) {
      setError(err.response?.data?.detail || 'Search failed. Please try again.');
      console.error('Search error:', err);
    } finally {
      setLoading(false);
    }
  }, [query, sortBy, sentiment, dateRange, minLikes]);

  const handleSeed = async () => {
    setSeeding(true);
    try {
      await seedDatabase();
      await loadStats();
      alert('Database seeded with sample posts from popular accounts!');
    } catch (err) {
      alert('Failed to seed database: ' + (err.response?.data?.detail || err.message));
    } finally {
      setSeeding(false);
    }
  };

  const formatNumber = (num) => {
    if (num >= 1000000) return (num / 1000000).toFixed(1) + 'M';
    if (num >= 1000) return (num / 1000).toFixed(1) + 'K';
    return num?.toString() || '0';
  };

  return (
    <div className="min-h-screen bg-x-darker">
      {/* Header */}
      <header className="sticky top-0 z-50 bg-x-darker/80 backdrop-blur-md border-b border-x-border">
        <div className="max-w-4xl mx-auto px-4 py-3">
          <div className="flex items-center justify-between mb-4">
            <div className="flex items-center gap-2">
              <Sparkles className="w-8 h-8 text-x-blue" />
              <h1 className="text-xl font-bold">Grok X Search</h1>
            </div>
            <div className="flex items-center gap-4 text-sm text-x-gray">
              {stats && (
                <span className="flex items-center gap-1">
                  <Database className="w-4 h-4" />
                  {stats.total_posts} posts
                </span>
              )}
              <button
                onClick={handleSeed}
                disabled={seeding}
                className="flex items-center gap-1 px-3 py-1 bg-x-blue/20 text-x-blue rounded-full hover:bg-x-blue/30 transition disabled:opacity-50"
              >
                {seeding ? <Loader2 className="w-4 h-4 animate-spin" /> : <Database className="w-4 h-4" />}
                Seed Data
              </button>
            </div>
          </div>

          {/* Search Form */}
          <form onSubmit={handleSearch} className="relative">
            <div className="flex gap-2">
              <div className="relative flex-1">
                <Search className="absolute left-4 top-1/2 -translate-y-1/2 w-5 h-5 text-x-gray" />
                <input
                  type="text"
                  value={query}
                  onChange={(e) => setQuery(e.target.value)}
                  placeholder="Search posts... (e.g., 'AI technology' or 'Tesla -stock')"
                  className="w-full pl-12 pr-4 py-3 bg-x-dark border border-x-border rounded-full placeholder-x-gray focus:outline-none focus:border-x-blue focus:ring-1 focus:ring-x-blue"
                  style={{ color: '#71767b' }}
                />
              </div>
              <button
                type="button"
                onClick={() => setShowFilters(!showFilters)}
                className={`px-4 py-3 border rounded-full transition ${showFilters ? 'bg-x-blue border-x-blue' : 'bg-x-dark border-x-border hover:border-x-gray'}`}
              >
                <Filter className="w-5 h-5" />
              </button>
              <button
                type="submit"
                disabled={loading || !query.trim()}
                className="px-6 py-3 bg-x-blue text-white font-semibold rounded-full hover:bg-x-blue/90 transition disabled:opacity-50 disabled:cursor-not-allowed"
              >
                {loading ? <Loader2 className="w-5 h-5 animate-spin" /> : 'Search'}
              </button>
            </div>

            {/* Filters Panel */}
            {showFilters && (
              <div className="mt-3 p-4 bg-x-dark border border-x-border rounded-xl">
                <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
                  <div>
                    <label className="block text-sm text-x-gray mb-1">Sort by</label>
                    <select
                      value={sortBy}
                      onChange={(e) => setSortBy(e.target.value)}
                      className="w-full px-3 py-2 bg-x-darker border border-x-border rounded-lg text-x-gray focus:outline-none focus:border-x-blue"
                    >
                      <option value="relevance">Relevance</option>
                      <option value="date">Most Recent</option>
                      <option value="engagement">Most Engaging</option>
                    </select>
                  </div>
                  <div>
                    <label className="block text-sm text-x-gray mb-1">Sentiment</label>
                    <select
                      value={sentiment}
                      onChange={(e) => setSentiment(e.target.value)}
                      className="w-full px-3 py-2 bg-x-darker border border-x-border rounded-lg text-x-gray focus:outline-none focus:border-x-blue"
                    >
                      <option value="any">Any</option>
                      <option value="positive">Positive</option>
                      <option value="neutral">Neutral</option>
                      <option value="negative">Negative</option>
                    </select>
                  </div>
                  <div>
                    <label className="block text-sm text-x-gray mb-1">Date Range</label>
                    <select
                      value={dateRange}
                      onChange={(e) => setDateRange(e.target.value)}
                      className="w-full px-3 py-2 bg-x-darker border border-x-border rounded-lg text-x-gray focus:outline-none focus:border-x-blue"
                    >
                      <option value="any">Any Time</option>
                      <option value="recent">Last 24h</option>
                      <option value="week">Last Week</option>
                      <option value="month">Last Month</option>
                    </select>
                  </div>
                  <div>
                    <label className="block text-sm text-x-gray mb-1">Min Likes</label>
                    <input
                      type="number"
                      value={minLikes}
                      onChange={(e) => setMinLikes(e.target.value)}
                      placeholder="e.g., 1000"
                      className="w-full px-3 py-2 bg-x-darker border border-x-border rounded-lg text-x-gray placeholder-x-gray focus:outline-none focus:border-x-blue"
                    />
                  </div>
                </div>
              </div>
            )}
          </form>

          {/* Search Tips */}
          {!results && !loading && (
            <div className="mt-3 text-sm text-x-gray">
              <span className="font-medium">Tips:</span> Use quotes for exact phrases, - to exclude terms, OR for alternatives
            </div>
          )}
        </div>
      </header>

      {/* Main Content */}
      <main className="max-w-4xl mx-auto px-4 py-6">
        {error && (
          <div className="mb-6 p-4 bg-red-500/10 border border-red-500/30 rounded-xl text-red-400">
            {error}
          </div>
        )}

        {loading && (
          <div className="flex flex-col items-center justify-center py-20">
            <Loader2 className="w-10 h-10 text-x-blue animate-spin mb-4" />
            <p className="text-x-gray">Searching with Grok AI...</p>
          </div>
        )}

        {results && !loading && (
          <>
            {/* Query Understanding */}
            {results.query_understanding && (
              <div className="mb-6 p-4 bg-x-dark border border-x-border rounded-xl">
                <div className="flex items-start gap-3">
                  <Sparkles className="w-5 h-5 text-x-blue mt-0.5" />
                  <div>
                    <p className="text-sm font-medium text-x-blue mb-1">Query Understanding</p>
                    <p className="text-white">{results.query_understanding.intent}</p>
                    {results.query_understanding.expanded_keywords?.length > 0 && (
                      <div className="mt-2 flex flex-wrap gap-1">
                        {results.query_understanding.expanded_keywords.slice(0, 8).map((kw, i) => (
                          <span key={i} className="px-2 py-0.5 bg-x-blue/20 text-x-blue text-xs rounded-full">
                            {kw}
                          </span>
                        ))}
                      </div>
                    )}
                  </div>
                </div>
              </div>
            )}

            {/* Summary */}
            {results.summary && (
              <div className="mb-6 p-4 bg-gradient-to-r from-x-blue/10 to-purple-500/10 border border-x-blue/30 rounded-xl">
                <div className="flex items-start gap-3">
                  <Sparkles className="w-5 h-5 text-x-blue mt-0.5 flex-shrink-0" />
                  <div>
                    <p className="text-sm font-medium text-x-blue mb-2">AI Summary</p>
                    <p className="text-gray-300 text-sm leading-relaxed whitespace-pre-line">{results.summary}</p>
                  </div>
                </div>
              </div>
            )}

            {/* Results Count */}
            <div className="mb-4 text-x-gray">
              Found <span className="text-white font-medium">{results.total}</span> posts
            </div>

            {/* Posts */}
            <div className="space-y-4">
              {results.posts.map((post) => (
                <PostCard key={post.id} post={post} formatNumber={formatNumber} />
              ))}
            </div>

            {results.posts.length === 0 && (
              <div className="text-center py-20 text-x-gray">
                <Search className="w-12 h-12 mx-auto mb-4 opacity-50" />
                <p className="text-lg">No posts found</p>
                <p className="text-sm mt-1">Try different keywords or adjust your filters</p>
              </div>
            )}
          </>
        )}

        {/* Empty State */}
        {!results && !loading && (
          <div className="text-center py-20">
            <Sparkles className="w-16 h-16 text-x-blue mx-auto mb-6 opacity-80" />
            <h2 className="text-2xl font-bold mb-2">Grok-Powered X Search</h2>
            <p className="text-x-gray max-w-md mx-auto mb-8">
              Search through posts using natural language. Grok AI understands your intent and finds the most relevant content.
            </p>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4 max-w-2xl mx-auto text-left">
              <FeatureCard
                icon={<Sparkles className="w-5 h-5" />}
                title="AI Query Understanding"
                description="Grok interprets your natural language queries"
              />
              <FeatureCard
                icon={<Filter className="w-5 h-5" />}
                title="Smart Filtering"
                description="Filter by sentiment, date, and engagement"
              />
              <FeatureCard
                icon={<TrendingUp className="w-5 h-5" />}
                title="Intelligent Summaries"
                description="Get AI-generated summaries of results"
              />
            </div>
          </div>
        )}
      </main>
    </div>
  );
}

function PostCard({ post, formatNumber }) {
  return (
    <div className="p-4 bg-x-dark border border-x-border rounded-xl hover:border-x-gray/50 transition">
      {/* Author */}
      <div className="flex items-center gap-3 mb-3">
        <div className="w-10 h-10 bg-x-blue/20 rounded-full flex items-center justify-center">
          <User className="w-5 h-5 text-x-blue" />
        </div>
        <div>
          <div className="flex items-center gap-1">
            <span className="font-bold">{post.account.display_name || post.account.username}</span>
            {post.account.verified && <CheckCircle className="w-4 h-4 text-x-blue" />}
          </div>
          <span className="text-x-gray text-sm">@{post.account.username}</span>
        </div>
        <span className="ml-auto text-x-gray text-sm">
          {formatDistanceToNow(new Date(post.created_at), { addSuffix: true })}
        </span>
      </div>

      {/* Content */}
      <p className="text-white mb-3 whitespace-pre-line">{post.content}</p>

      {/* Media Display */}
      {post.has_media && post.media_urls?.length > 0 && (
        <div className="mb-3 grid gap-2" style={{ gridTemplateColumns: post.media_urls.length === 1 ? '1fr' : 'repeat(2, 1fr)' }}>
          {post.media_urls.slice(0, 4).map((url, i) => (
            <a key={i} href={url} target="_blank" rel="noopener noreferrer">
              <img 
                src={url} 
                alt={`Media ${i + 1}`}
                className="w-full h-48 object-cover rounded-xl border border-x-border hover:opacity-90 transition"
                onError={(e) => { e.target.style.display = 'none'; }}
              />
            </a>
          ))}
        </div>
      )}

      {/* External Links */}
      {post.has_links && post.links?.length > 0 && (
        <div className="mb-3 space-y-2">
          {post.links.slice(0, 2).map((link, i) => (
            <a 
              key={i}
              href={link}
              target="_blank"
              rel="noopener noreferrer"
              className="flex items-center gap-2 p-2 bg-x-darker border border-x-border rounded-lg hover:border-x-blue transition text-sm text-x-blue truncate"
            >
              <ExternalLink className="w-4 h-4 flex-shrink-0" />
              <span className="truncate">{link}</span>
            </a>
          ))}
        </div>
      )}

      {/* AI Metadata */}
      {(post.topics?.length > 0 || post.sentiment) && (
        <div className="mb-3 flex flex-wrap gap-2">
          {post.sentiment && (
            <span className={`px-2 py-0.5 text-xs rounded-full ${
              post.sentiment === 'positive' ? 'bg-green-500/20 text-green-400' :
              post.sentiment === 'negative' ? 'bg-red-500/20 text-red-400' :
              'bg-gray-500/20 text-gray-400'
            }`}>
              {post.sentiment}
            </span>
          )}
          {post.topics?.slice(0, 3).map((topic, i) => (
            <span key={i} className="px-2 py-0.5 bg-x-blue/10 text-x-blue text-xs rounded-full">
              {topic}
            </span>
          ))}
        </div>
      )}

      {/* Engagement */}
      <div className="flex items-center gap-6 text-x-gray text-sm">
        <span className="flex items-center gap-1 hover:text-x-blue transition cursor-pointer">
          <MessageCircle className="w-4 h-4" />
          {formatNumber(post.replies)}
        </span>
        <span className="flex items-center gap-1 hover:text-green-400 transition cursor-pointer">
          <Repeat2 className="w-4 h-4" />
          {formatNumber(post.retweets)}
        </span>
        <span className="flex items-center gap-1 hover:text-red-400 transition cursor-pointer">
          <Heart className="w-4 h-4" />
          {formatNumber(post.likes)}
        </span>
        <span className="flex items-center gap-1">
          <Eye className="w-4 h-4" />
          {formatNumber(post.views)}
        </span>
      </div>
    </div>
  );
}

function FeatureCard({ icon, title, description }) {
  return (
    <div className="p-4 bg-x-dark border border-x-border rounded-xl">
      <div className="text-x-blue mb-2">{icon}</div>
      <h3 className="font-medium mb-1">{title}</h3>
      <p className="text-sm text-x-gray">{description}</p>
    </div>
  );
}

export default App;
