"use client"

import { Article } from "@/lib/api"
import { motion } from "framer-motion"
import { TrendingUp, TrendingDown, Minus, ExternalLink, Languages } from "lucide-react"

interface ArticleCardProps {
    article: Article
    index: number
}

export function ArticleCard({ article, index }: ArticleCardProps) {
    const getSentimentColor = (sentiment: string) => {
        switch (sentiment.toLowerCase()) {
            case 'positive':
                return 'text-green-600 dark:text-green-400 bg-green-50 dark:bg-green-950/30'
            case 'negative':
                return 'text-red-600 dark:text-red-400 bg-red-50 dark:bg-red-950/30'
            default:
                return 'text-gray-600 dark:text-gray-400 bg-gray-50 dark:bg-gray-950/30'
        }
    }

    const getSentimentIcon = (sentiment: string) => {
        switch (sentiment.toLowerCase()) {
            case 'positive':
                return <TrendingUp className="h-4 w-4" />
            case 'negative':
                return <TrendingDown className="h-4 w-4" />
            default:
                return <Minus className="h-4 w-4" />
        }
    }

    return (
        <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.3, delay: index * 0.05 }}
            className="group relative overflow-hidden rounded-xl border border-border bg-card p-6 shadow-sm transition-all hover:shadow-lg hover:scale-[1.02]"
        >
            {/* Gradient border effect on hover */}
            <div className="absolute inset-0 -z-10 bg-gradient-to-br from-primary/10 via-secondary/10 to-accent/10 opacity-0 transition-opacity group-hover:opacity-100" />

            <div className="space-y-4">
                {/* Header */}
                <div className="flex items-start justify-between gap-4">
                    <div className="flex-1">
                        <h3 className="font-semibold text-lg leading-tight text-foreground line-clamp-2">
                            {article.title}
                        </h3>
                        <p className="mt-1 text-sm text-muted-foreground">
                            {article.company} {article.resolved_ticker && `(${article.resolved_ticker})`}
                            {article.is_translated && (
                                <span className="ml-2 inline-flex items-center gap-1 rounded bg-blue-100 px-1.5 py-0.5 text-[10px] font-medium text-blue-800 dark:bg-blue-900/30 dark:text-blue-300">
                                    <Languages className="h-3 w-3" />
                                    Translated
                                </span>
                            )}
                        </p>
                    </div>

                    {/* Sentiment Badge */}
                    <div className={`flex items-center gap-1.5 rounded-full px-3 py-1.5 text-xs font-medium ${getSentimentColor(article.sentiment)}`}>
                        {getSentimentIcon(article.sentiment)}
                        {article.sentiment}
                    </div>
                </div>

                {/* Summary */}
                <p className="text-sm text-muted-foreground line-clamp-3">
                    {article.summary}
                </p>

                {/* Footer */}
                <div className="flex items-center justify-between pt-2 border-t border-border">
                    {article.current_price && !article.current_price.includes('Error') ? (
                        <div className="text-sm">
                            <span className="text-muted-foreground">Price: </span>
                            <span className="font-semibold text-primary">{article.current_price}</span>
                        </div>
                    ) : (
                        <div className="text-sm text-muted-foreground">Price unavailable</div>
                    )}

                    {article.url && (
                        <a
                            href={article.url}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="inline-flex items-center gap-1 text-sm text-accent hover:text-accent/80 transition-colors"
                        >
                            Read more
                            <ExternalLink className="h-3.5 w-3.5" />
                        </a>
                    )}
                </div>
            </div>
        </motion.div>
    )
}
