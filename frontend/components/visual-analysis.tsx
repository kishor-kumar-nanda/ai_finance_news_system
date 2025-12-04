"use client"

import { Article } from "@/lib/api"
import { motion } from "framer-motion"
import { PieChart, Pie, Cell, ResponsiveContainer, BarChart, Bar, XAxis, YAxis, Tooltip, Legend } from "recharts"
import { TrendingUp, TrendingDown, Minus, DollarSign, Building2, Calendar } from "lucide-react"

interface VisualAnalysisProps {
    articles: Article[]
}

export function VisualAnalysis({ articles }: VisualAnalysisProps) {
    // Sentiment distribution
    const sentimentData = [
        {
            name: "Positive",
            value: articles.filter(a => a.sentiment?.toLowerCase() === 'positive').length,
            color: "#22c55e"
        },
        {
            name: "Negative",
            value: articles.filter(a => a.sentiment?.toLowerCase() === 'negative').length,
            color: "#ef4444"
        },
        {
            name: "Neutral",
            value: articles.filter(a => a.sentiment?.toLowerCase() === 'neutral').length,
            color: "#94a3b8"
        }
    ].filter(d => d.value > 0)

    // Company distribution (top 5)
    const companyCount = articles.reduce((acc, article) => {
        const company = article.company || 'Unknown'
        acc[company] = (acc[company] || 0) + 1
        return acc
    }, {} as Record<string, number>)

    const companyData = Object.entries(companyCount)
        .map(([name, count]) => ({ name, count }))
        .sort((a, b) => b.count - a.count)
        .slice(0, 5)

    // Stats
    const totalArticles = articles.length
    const avgSentiment = sentimentData.find(d => d.name === "Positive")?.value || 0
    const positivePercentage = totalArticles > 0 ? Math.round((avgSentiment / totalArticles) * 100) : 0

    return (
        <div className="space-y-6">
            {/* Stats Cards */}
            <div className="grid grid-cols-1 md:grid-cols- lg:grid-cols-4 gap-4">
                <motion.div
                    initial={{ opacity: 0, y: 20 }}
                    animate={{ opacity: 1, y: 0 }}
                    className="rounded-xl border-2 border-border bg-gradient-to-br from-primary/10 to-primary/5 p-6"
                >
                    <div className="flex items-center justify-between">
                        <div>
                            <p className="text-sm text-muted-foreground">Total Articles</p>
                            <p className="text-3xl font-bold text-primary mt-1">{totalArticles}</p>
                        </div>
                        <div className="h-12 w-12 rounded-full bg-primary/20 flex items-center justify-center">
                            <Building2 className="h-6 w-6 text-primary" />
                        </div>
                    </div>
                </motion.div>

                <motion.div
                    initial={{ opacity: 0, y: 20 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ delay: 0.1 }}
                    className="rounded-xl border-2 border-border bg-gradient-to-br from-green-500/10 to-green-500/5 p-6"
                >
                    <div className="flex items-center justify-between">
                        <div>
                            <p className="text-sm text-muted-foreground">Positive Sentiment</p>
                            <p className="text-3xl font-bold text-green-600 dark:text-green-400 mt-1">{positivePercentage}%</p>
                        </div>
                        <div className="h-12 w-12 rounded-full bg-green-500/20 flex items-center justify-center">
                            <TrendingUp className="h-6 w-6 text-green-600 dark:text-green-400" />
                        </div>
                    </div>
                </motion.div>

                <motion.div
                    initial={{ opacity: 0, y: 20 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ delay: 0.2 }}
                    className="rounded-xl border-2 border-border bg-gradient-to-br from-secondary/10 to-secondary/5 p-6"
                >
                    <div className="flex items-center justify-between">
                        <div>
                            <p className="text-sm text-muted-foreground">Companies Tracked</p>
                            <p className="text-3xl font-bold text-secondary mt-1">{Object.keys(companyCount).length}</p>
                        </div>
                        <div className="h-12 w-12 rounded-full bg-secondary/20 flex items-center justify-center">
                            <DollarSign className="h-6 w-6 text-secondary" />
                        </div>
                    </div>
                </motion.div>

                <motion.div
                    initial={{ opacity: 0, y: 20 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ delay: 0.3 }}
                    className="rounded-xl border-2 border-border bg-gradient-to-br from-accent/10 to-accent/5 p-6"
                >
                    <div className="flex items-center justify-between">
                        <div>
                            <p className="text-sm text-muted-foreground">Analysis Date</p>
                            <p className="text-lg font-bold text-accent mt-1">{new Date().toLocaleDateString()}</p>
                        </div>
                        <div className="h-12 w-12 rounded-full bg-accent/20 flex items-center justify-center">
                            <Calendar className="h-6 w-6 text-accent" />
                        </div>
                    </div>
                </motion.div>
            </div>

            {/* Charts Row */}
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
                {/* Sentiment Pie Chart */}
                <motion.div
                    initial={{ opacity: 0, scale: 0.95 }}
                    animate={{ opacity: 1, scale: 1 }}
                    transition={{ delay: 0.4 }}
                    className="rounded-xl border-2 border-border bg-card p-6"
                >
                    <h3 className="text-lg font-semibold mb-4">Sentiment Distribution</h3>
                    <ResponsiveContainer width="100%" height={250}>
                        <PieChart>
                            <Pie
                                data={sentimentData}
                                cx="50%"
                                cy="50%"
                                labelLine={false}
                                label={({ name, percent }) => `${name}: ${((percent || 0) * 100).toFixed(0)}%`}
                                outerRadius={80}
                                fill="#8884d8"
                                dataKey="value"
                            >
                                {sentimentData.map((entry, index) => (
                                    <Cell key={`cell-${index}`} fill={entry.color} />
                                ))}
                            </Pie>
                            <Tooltip />
                        </PieChart>
                    </ResponsiveContainer>
                    <div className="flex justify-center gap-4 mt-4">
                        {sentimentData.map((item, index) => (
                            <div key={index} className="flex items-center gap-2">
                                <div className="w-3 h-3 rounded-full" style={{ backgroundColor: item.color }} />
                                <span className="text-sm text-muted-foreground">{item.name} ({item.value})</span>
                            </div>
                        ))}
                    </div>
                </motion.div>

                {/* Company Bar Chart */}
                <motion.div
                    initial={{ opacity: 0, scale: 0.95 }}
                    animate={{ opacity: 1, scale: 1 }}
                    transition={{ delay: 0.5 }}
                    className="rounded-xl border-2 border-border bg-card p-6"
                >
                    <h3 className="text-lg font-semibold mb-4">Top Companies (by article count)</h3>
                    <ResponsiveContainer width="100%" height={250}>
                        <BarChart data={companyData}>
                            <XAxis dataKey="name" tick={{ fontSize: 12 }} />
                            <YAxis />
                            <Tooltip />
                            <Bar dataKey="count" fill="url(#colorGradient)" radius={[8, 8, 0, 0]} />
                            <defs>
                                <linearGradient id="colorGradient" x1="0" y1="0" x2="0" y2="1">
                                    <stop offset="0%" stopColor="var(--primary)" stopOpacity={0.8} />
                                    <stop offset="100%" stopColor="var(--secondary)" stopOpacity={0.8} />
                                </linearGradient>
                            </defs>
                        </BarChart>
                    </ResponsiveContainer>
                </motion.div>
            </div>
        </div>
    )
}
