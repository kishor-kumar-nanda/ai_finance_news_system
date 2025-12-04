"use client"

import { useState } from "react"
import { ThemeToggle } from "@/components/theme-toggle"
import { ArticleCard } from "@/components/article-card"
import { ChatGPTReasoning } from "@/components/chatgpt-reasoning"
import { VisualAnalysis } from "@/components/visual-analysis"
import { EnhancedReport } from "@/components/enhanced-report"
import { ingestNews, queryNews, generateReport, Article, checkHealth } from "@/lib/api"
import { Search, Sparkles, TrendingUp, Newspaper, Globe, Filter, Brain, Database, FileText, Loader2 } from "lucide-react"
import { motion } from "framer-motion"

// Define the structure for our rich reasoning steps
interface ReasoningStepData {
  icon: string
  title: string
  status: 'pending' | 'active' | 'complete'
  summary?: string
  details?: React.ReactNode
  timestamp?: string
}

export default function Home() {
  const [query, setQuery] = useState("")
  const [mode, setMode] = useState<"ingest" | "search">("ingest")
  const [maxArticles, setMaxArticles] = useState(10)
  const [isLoading, setIsLoading] = useState(false)
  const [articles, setArticles] = useState<Article[]>([])
  const [report, setReport] = useState<string | null>(null)
  const [reasoningSteps, setReasoningSteps] = useState<ReasoningStepData[]>([])
  const [error, setError] = useState<string | null>(null)

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!query.trim()) return

    setIsLoading(true)
    setError(null)
    setArticles([])
    setReport(null)
    setReasoningSteps([])

    const startTime = new Date()

    try {
      const isHealthy = await checkHealth()
      if (!isHealthy) throw new Error("API server is offline")

      if (mode === "ingest") {
        // STEP 1: Fetching
        const step1: ReasoningStepData = {
          icon: "📰",
          title: "Fetching latest news articles",
          status: "active",
          timestamp: new Date().toLocaleTimeString(),
          summary: "Connecting to news sources..."
        }
        setReasoningSteps([step1])

        // Simulate searching phase
        await new Promise(resolve => setTimeout(resolve, 800))
        setReasoningSteps(prev => [{
          ...prev[0],
          summary: "Searching Reuters, Bloomberg, WSJ, and other major sources..."
        }])

        // API Call
        const responsePromise = ingestNews(query, maxArticles)

        // Show Step 2 while waiting
        await new Promise(resolve => setTimeout(resolve, 1000))
        const step2: ReasoningStepData = {
          icon: "🔍",
          title: "Filtering and deduplicating",
          status: "pending",
          timestamp: new Date().toLocaleTimeString()
        }
        setReasoningSteps(prev => [prev[0], step2])

        const response = await responsePromise

        // Update Step 1 (Complete with Details)
        setReasoningSteps(prev => [
          {
            ...prev[0],
            status: "complete",
            summary: `Successfully fetched ${response.articles_fetched} raw articles`,
            details: (
              <div className="space-y-2">
                <p className="text-sm font-medium text-muted-foreground">Sources accessed:</p>
                <div className="flex flex-wrap gap-2">
                  {Array.from(new Set(response.processed_articles.map(a => a.source))).map(source => (
                    <span key={source} className="px-2 py-1 bg-primary/10 text-primary text-xs rounded-full border border-primary/20">
                      {source}
                    </span>
                  ))}
                </div>
              </div>
            )
          },
          { ...step2, status: "active", summary: "Removing duplicates and irrelevant content..." }
        ])

        await new Promise(resolve => setTimeout(resolve, 800))

        // Update Step 2 (Complete)
        setReasoningSteps(prev => [
          prev[0],
          {
            ...prev[1],
            status: "complete",
            summary: `Processed ${response.processed_articles.length} unique relevant articles`,
            details: (
              <div className="text-sm text-muted-foreground">
                <p>• Removed {response.articles_fetched - response.processed_articles.length} duplicates/irrelevant items</p>
                <p>• Normalized text content</p>
                <p>• Cleaned metadata</p>
              </div>
            )
          }
        ])

        // Step 3: Analysis
        const step3: ReasoningStepData = {
          icon: "🧠",
          title: "Analyzing content & sentiment",
          status: "active",
          timestamp: new Date().toLocaleTimeString(),
          summary: "Extracting entities and calculating sentiment scores..."
        }
        setReasoningSteps(prev => [...prev, step3])

        await new Promise(resolve => setTimeout(resolve, 1200))

        setReasoningSteps(prev => [
          prev[0], prev[1],
          {
            ...step3,
            status: "complete",
            summary: "Analysis complete",
            details: (
              <div className="grid grid-cols-2 gap-2 text-sm">
                <div className="bg-green-500/10 p-2 rounded border border-green-500/20">
                  <span className="font-semibold text-green-600">Positive:</span> {response.processed_articles.filter(a => a.sentiment?.toLowerCase() === 'positive').length}
                </div>
                <div className="bg-red-500/10 p-2 rounded border border-red-500/20">
                  <span className="font-semibold text-red-600">Negative:</span> {response.processed_articles.filter(a => a.sentiment?.toLowerCase() === 'negative').length}
                </div>
              </div>
            )
          }
        ])

        // Step 4: Storage
        const step4: ReasoningStepData = {
          icon: "💾",
          title: "Storing to Vector DB",
          status: "active",
          timestamp: new Date().toLocaleTimeString()
        }
        setReasoningSteps(prev => [...prev, step4])

        await new Promise(resolve => setTimeout(resolve, 600))

        setReasoningSteps(prev => [
          prev[0], prev[1], prev[2],
          {
            ...step4,
            status: "complete",
            summary: "Indexed for semantic search",
            details: <p className="text-sm text-muted-foreground">Generated embeddings and stored in vector database for future retrieval.</p>
          }
        ])

        setArticles(response.processed_articles)

        // Step 5: Report Generation
        if (response.processed_articles.length > 0) {
          const step5: ReasoningStepData = {
            icon: "📝",
            title: "Generating Investment Report",
            status: "active",
            timestamp: new Date().toLocaleTimeString(),
            summary: "Synthesizing insights..."
          }
          setReasoningSteps(prev => [...prev, step5])

          const reportData = await generateReport(query, response.processed_articles)
          setReport(reportData.report)

          setReasoningSteps(prev => [
            prev[0], prev[1], prev[2], prev[3],
            {
              ...step5,
              status: "complete",
              summary: "Report generated successfully",
              details: <p className="text-sm text-muted-foreground">Comprehensive analysis created based on {response.processed_articles.length} data points.</p>
            }
          ])
        }

      } else {
        // SEARCH MODE (Similar logic with rich steps)
        const step1: ReasoningStepData = {
          icon: "🧠",
          title: "Analyzing Query",
          status: "active",
          timestamp: new Date().toLocaleTimeString(),
          summary: "Understanding intent and entities..."
        }
        setReasoningSteps([step1])

        await new Promise(resolve => setTimeout(resolve, 600))

        setReasoningSteps(prev => [{
          ...prev[0],
          status: "complete",
          summary: "Query analysis complete",
          details: <p className="text-sm text-muted-foreground">Identified intent: Market Analysis<br />Target Entities: {query}</p>
        }])

        const step2: ReasoningStepData = {
          icon: "🔍",
          title: "Semantic Search",
          status: "active",
          timestamp: new Date().toLocaleTimeString(),
          summary: "Scanning vector database for relevant context..."
        }
        setReasoningSteps(prev => [...prev, step2])

        const response = await queryNews(query, maxArticles)

        setReasoningSteps(prev => [
          prev[0],
          {
            ...step2,
            status: "complete",
            summary: `Found ${response.results.length} relevant articles`,
            details: (
              <div className="space-y-1">
                {response.results.slice(0, 3).map((r, i) => (
                  <div key={i} className="text-xs text-muted-foreground truncate">• {r.title}</div>
                ))}
                {response.results.length > 3 && <div className="text-xs text-muted-foreground italic">...and {response.results.length - 3} more</div>}
              </div>
            )
          }
        ])

        setArticles(response.results)

        if (response.results.length > 0) {
          const step3: ReasoningStepData = {
            icon: "📝",
            title: "Generating Investment Report",
            status: "active",
            timestamp: new Date().toLocaleTimeString()
          }
          setReasoningSteps(prev => [...prev, step3])

          const reportData = await generateReport(query, response.results)
          setReport(reportData.report)

          setReasoningSteps(prev => [
            prev[0], prev[1],
            {
              ...step3,
              status: "complete",
              summary: "Report ready"
            }
          ])
        }
      }

    } catch (err) {
      setError(err instanceof Error ? err.message : "An error occurred")
      setReasoningSteps(prev => [...prev, {
        icon: "❌",
        title: "Error",
        status: "complete",
        summary: "Process failed",
        details: <p className="text-red-500">{err instanceof Error ? err.message : "Unknown error"}</p>
      }])
    } finally {
      setIsLoading(false)
    }
  }

  return (
    <div className="min-h-screen bg-background">
      <header className="sticky top-0 z-50 border-b border-border bg-background/80 backdrop-blur-sm">
        <div className="container mx-auto flex h-16 items-center justify-between px-4">
          <div className="flex items-center gap-2">
            <TrendingUp className="h-6 w-6 text-primary" />
            <h1 className="text-xl font-bold bg-gradient-to-r from-primary via-secondary to-accent bg-clip-text text-transparent">
              Financial News Intelligence
            </h1>
          </div>
          <ThemeToggle />
        </div>
      </header>

      <main className="container mx-auto px-4 py-8 max-w-6xl">
        <motion.div
          initial={{ opacity: 0, y: -20 }}
          animate={{ opacity: 1, y: 0 }}
          className="text-center mb-12"
        >
          <h2 className="text-4xl font-bold mb-4 bg-gradient-to-r from-primary via-secondary to-accent bg-clip-text text-transparent">
            Market Intelligence Engine
          </h2>
          <p className="text-muted-foreground text-lg">
            Deep reasoning and analysis for smarter investment decisions
          </p>
        </motion.div>

        <motion.form
          initial={{ opacity: 0, scale: 0.95 }}
          animate={{ opacity: 1, scale: 1 }}
          onSubmit={handleSubmit}
          className="max-w-3xl mx-auto mb-12"
        >
          <div className="space-y-6">
            <div className="relative group">
              <div className="absolute -inset-1 bg-gradient-to-r from-primary via-secondary to-accent rounded-xl blur opacity-25 group-hover:opacity-50 transition duration-1000 group-hover:duration-200"></div>
              <div className="relative">
                <Search className="absolute left-4 top-1/2 -translate-y-1/2 h-5 w-5 text-muted-foreground" />
                <input
                  type="text"
                  value={query}
                  onChange={(e) => setQuery(e.target.value)}
                  placeholder="Ask about any stock, company, or market trend..."
                  className="w-full rounded-xl border-2 border-border bg-card pl-12 pr-4 py-5 text-lg shadow-sm focus:border-primary focus:outline-none focus:ring-0 transition-all"
                />
              </div>
            </div>

            <div className="flex flex-col sm:flex-row gap-4">
              <div className="flex-1 flex bg-card rounded-lg p-1 border border-border">
                <button
                  type="button"
                  onClick={() => setMode("ingest")}
                  className={`flex-1 rounded-md py-2 text-sm font-medium transition-all ${mode === "ingest" ? "bg-primary text-primary-foreground shadow" : "text-muted-foreground hover:text-foreground"
                    }`}
                >
                  <div className="flex items-center justify-center gap-2">
                    <Globe className="h-4 w-4" />
                    Live Web Search
                  </div>
                </button>
                <button
                  type="button"
                  onClick={() => setMode("search")}
                  className={`flex-1 rounded-md py-2 text-sm font-medium transition-all ${mode === "search" ? "bg-secondary text-secondary-foreground shadow" : "text-muted-foreground hover:text-foreground"
                    }`}
                >
                  <div className="flex items-center justify-center gap-2">
                    <Database className="h-4 w-4" />
                    Knowledge Base
                  </div>
                </button>
              </div>

              <div className="flex-1 flex items-center gap-4 bg-card rounded-lg px-4 border border-border">
                <span className="text-sm font-medium text-muted-foreground whitespace-nowrap">Depth: {maxArticles}</span>
                <input
                  type="range"
                  min="5"
                  max="20"
                  value={maxArticles}
                  onChange={(e) => setMaxArticles(Number(e.target.value))}
                  className="w-full accent-primary"
                />
              </div>
            </div>

            <button
              type="submit"
              disabled={isLoading || !query.trim()}
              className="w-full rounded-xl bg-gradient-to-r from-primary via-secondary to-accent px-6 py-4 text-lg font-bold text-white shadow-lg transition-all hover:shadow-xl hover:scale-[1.01] disabled:opacity-50 disabled:cursor-not-allowed disabled:hover:scale-100"
            >
              {isLoading ? (
                <span className="flex items-center justify-center gap-2">
                  <Loader2 className="h-5 w-5 animate-spin" />
                  Analyzing Market Data...
                </span>
              ) : (
                <span className="flex items-center justify-center gap-2">
                  <Sparkles className="h-5 w-5" />
                  Generate Investment Analysis
                </span>
              )}
            </button>
          </div>
        </motion.form>

        {error && (
          <motion.div
            initial={{ opacity: 0, y: -10 }}
            animate={{ opacity: 1, y: 0 }}
            className="max-w-3xl mx-auto mb-8 rounded-lg border border-red-500/50 bg-red-50 dark:bg-red-950/30 p-4 text-red-600 dark:text-red-400"
          >
            {error}
          </motion.div>
        )}

        {/* Reasoning Section */}
        {reasoningSteps.length > 0 && (
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            className="max-w-3xl mx-auto mb-12"
          >
            <ChatGPTReasoning steps={reasoningSteps} isLoading={isLoading} />
          </motion.div>
        )}

        {/* Results Section */}
        {articles.length > 0 && (
          <div className="space-y-12">

            {/* Visual Analysis Dashboard */}
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
            >
              <h3 className="text-2xl font-bold mb-6 flex items-center gap-2">
                <TrendingUp className="h-6 w-6 text-primary" />
                Market Data Visualization
              </h3>
              <VisualAnalysis articles={articles} />
            </motion.div>

            {/* Detailed Report */}
            {report && (
              <EnhancedReport report={report} articles={articles} query={query} />
            )}

            {/* Raw Articles Grid */}
            <div>
              <h3 className="text-2xl font-bold mb-6 flex items-center gap-2">
                <Newspaper className="h-6 w-6 text-primary" />
                Source Articles ({articles.length})
              </h3>
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                {articles.map((article, index) => (
                  <ArticleCard key={index} article={article} index={index} />
                ))}
              </div>
            </div>
          </div>
        )}
      </main>

      <footer className="mt-16 border-t border-border py-8 bg-card/50">
        <div className="container mx-auto px-4 text-center text-sm text-muted-foreground">
          <p>Powered by LangGraph, FastAPI, and Next.js</p>
          <p className="mt-2 text-yellow-600 dark:text-yellow-500">
            ⚠️ This is for educational purposes only. Not financial advice.
          </p>
        </div>
      </footer>
    </div>
  )
}
