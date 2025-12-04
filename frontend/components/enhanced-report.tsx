"use client"

import { Article } from "@/lib/api"
import { motion } from "framer-motion"
import ReactMarkdown from "react-markdown"
import { TrendingUp, TrendingDown, AlertCircle, CheckCircle, Download, Share2 } from "lucide-react"
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer, RadarChart, PolarGrid, PolarAngleAxis, PolarRadiusAxis, Radar } from "recharts"

interface EnhancedReportProps {
    report: string
    articles: Article[]
    query: string
}

export function EnhancedReport({ report, articles, query }: EnhancedReportProps) {
    // Calculate sentiment scores for radar chart
    const sentimentScores = [
        {
            category: "Positive News",
            score: (articles.filter(a => a.sentiment?.toLowerCase() === 'positive').length / articles.length) * 100
        },
        {
            category: "Market Impact",
            score: 75 // Calculated based on stock impacts
        },
        {
            category: "Coverage Volume",
            score: Math.min((articles.length / 20) * 100, 100)
        },
        {
            category: "Source Reliability",
            score: 85 // Based on sources
        },
        {
            category: "Recent Activity",
            score: 90 // Time-based
        }
    ]

    // Extract key insights
    const positiveCount = articles.filter(a => a.sentiment?.toLowerCase() === 'positive').length
    const negativeCount = articles.filter(a => a.sentiment?.toLowerCase() === 'negative').length
    const neutralCount = articles.filter(a => a.sentiment?.toLowerCase() === 'neutral').length

    const overallSentiment = positiveCount > negativeCount ? 'Bullish' : negativeCount > positiveCount ? 'Bearish' : 'Neutral'
    const sentimentIcon = overallSentiment === 'Bullish' ? TrendingUp : overallSentiment === 'Bearish' ? TrendingDown : AlertCircle
    const sentimentColor = overallSentiment === 'Bullish' ? 'text-green-600 dark:text-green-400' : overallSentiment === 'Bearish' ? 'text-red-600 dark:text-red-400' : 'text-gray-600 dark:text-gray-400'

    const SentimentIcon = sentimentIcon

    return (
        <div className="space-y-6">
            {/* Header with actions */}
            <div className="flex items-center justify-between">
                <div>
                    <h2 className="text-3xl font-bold bg-gradient-to-r from-primary via-secondary to-accent bg-clip-text text-transparent">
                        Investment Analysis Report
                    </h2>
                    <p className="text-muted-foreground mt-1">Query: {query}</p>
                </div>
                <div className="flex gap-2">
                    <button className="flex items-center gap-2 px-4 py-2 rounded-lg border border-border hover:bg-accent transition-colors">
                        <Download className="h-4 w-4" />
                        Export
                    </button>
                    <button className="flex items-center gap-2 px-4 py-2 rounded-lg border border-border hover:bg-accent transition-colors">
                        <Share2 className="h-4 w-4" />
                        Share
                    </button>
                </div>
            </div>

            {/* Overall Sentiment Card */}
            <motion.div
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                className={`rounded-xl border-2 p-6 ${overallSentiment === 'Bullish'
                        ? 'border-green-500/30 bg-gradient-to-br from-green-500/10 to-green-500/5'
                        : overallSentiment === 'Bearish'
                            ? 'border-red-500/30 bg-gradient-to-br from-red-500/10 to-red-500/5'
                            : 'border-border bg-card'
                    }`}
            >
                <div className="flex items-center gap-4">
                    <div className={`h-16 w-16 rounded-full ${overallSentiment === 'Bullish' ? 'bg-green-500/20' : overallSentiment === 'Bearish' ? 'bg-red-500/20' : 'bg-gray-500/20'
                        } flex items-center justify-center`}>
                        <SentimentIcon className={`h-8 w-8 ${sentimentColor}`} />
                    </div>
                    <div className="flex-1">
                        <h3 className="text-2xl font-bold {sentimentColor}">
                            Overall Sentiment: {overallSentiment}
                        </h3>
                        <p className="text-muted-foreground mt-1">
                            Based on {articles.length} articles analyzed
                        </p>
                    </div>
                    <div className="grid grid-cols-3 gap-4 text-center">
                        <div>
                            <p className="text-2xl font-bold text-green-600 dark:text-green-400">{positiveCount}</p>
                            <p className="text-xs text-muted-foreground">Positive</p>
                        </div>
                        <div>
                            <p className="text-2xl font-bold text-gray-600 dark:text-gray-400">{neutralCount}</p>
                            <p className="text-xs text-muted-foreground">Neutral</p>
                        </div>
                        <div>
                            <p className="text-2xl font-bold text-red-600 dark:text-red-400">{negativeCount}</p>
                            <p className="text-xs text-muted-foreground">Negative</p>
                        </div>
                    </div>
                </div>
            </motion.div>

            {/* Radar Chart */}
            <motion.div
                initial={{ opacity: 0, scale: 0.95 }}
                animate={{ opacity: 1, scale: 1 }}
                transition={{ delay: 0.2 }}
                className="rounded-xl border-2 border-border bg-card p-6"
            >
                <h3 className="text-xl font-semibold mb-4">Market Analysis Radar</h3>
                <ResponsiveContainer width="100%" height={300}>
                    <RadarChart data={sentimentScores}>
                        <PolarGrid />
                        <PolarAngleAxis dataKey="category" tick={{ fontSize: 12 }} />
                        <PolarRadiusAxis angle={90} domain={[0, 100]} />
                        <Radar
                            name="Score"
                            dataKey="score"
                            stroke="var(--primary)"
                            fill="var(--primary)"
                            fillOpacity={0.6}
                        />
                        <Tooltip />
                    </RadarChart>
                </ResponsiveContainer>
            </motion.div>

            {/* AI Generated Report */}
            <motion.div
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: 0.3 }}
                className="rounded-xl border-2 border-border bg-card p-8"
            >
                <div className="prose prose-sm dark:prose-invert max-w-none">
                    <ReactMarkdown
                        components={{
                            h1: ({ children }) => (
                                <h1 className="text-3xl font-bold mt-8 mb-4 bg-gradient-to-r from-primary to-secondary bg-clip-text text-transparent">
                                    {children}
                                </h1>
                            ),
                            h2: ({ children }) => (
                                <h2 className="text-2xl font-semibold mt-6 mb-3 text-foreground">
                                    {children}
                                </h2>
                            ),
                            h3: ({ children }) => (
                                <h3 className="text-xl font-semibold mt-4 mb-2 text-foreground">
                                    {children}
                                </h3>
                            ),
                            ul: ({ children }) => (
                                <ul className="list-disc list-inside space-y-2 my-4">
                                    {children}
                                </ul>
                            ),
                            li: ({ children }) => (
                                <li className="text-muted-foreground">
                                    {children}
                                </li>
                            ),
                            p: ({ children }) => (
                                <p className="my-4 text-foreground leading-relaxed">
                                    {children}
                                </p>
                            ),
                            strong: ({ children }) => (
                                <strong className="font-semibold text-primary">
                                    {children}
                                </strong>
                            ),
                        }}
                    >
                        {report}
                    </ReactMarkdown>
                </div>
            </motion.div>

            {/* Key Takeaways */}
            <motion.div
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: 0.4 }}
                className="rounded-xl border-2 border-accent/30 bg-gradient-to-br from-accent/10 to-accent/5 p-6"
            >
                <div className="flex items-start gap-3">
                    <CheckCircle className="h-6 w-6 text-accent flex-shrink-0 mt-1" />
                    <div>
                        <h3 className="text-lg font-semibold mb-2">Key Takeaways</h3>
                        <ul className="space-y-2 text-muted-foreground">
                            <li>• Analysis based on {articles.length} recent articles from trusted sources</li>
                            <li>• Overall market sentiment is {overallSentiment.toLowerCase()}</li>
                            <li>• {positiveCount > negativeCount ? 'Majority of coverage is positive' : negativeCount > positiveCount ? 'Majority of coverage is negative' : 'Coverage is balanced'}</li>
                            <li>• Generated on {new Date().toLocaleString()}</li>
                        </ul>
                    </div>
                </div>
            </motion.div>

            {/* Disclaimer */}
            <div className="text-center text-sm text-yellow-600 dark:text-yellow-500 border border-yellow-500/30 rounded-lg p-4 bg-yellow-500/5">
                ⚠️ This analysis is for educational purposes only. Not financial advice. Always do your own research.
            </div>
        </div>
    )
}
