"use client"

import { motion, AnimatePresence } from "framer-motion"
import { ChevronDown, ChevronRight, Check, Loader2, ExternalLink } from "lucide-react"
import { useState } from "react"

interface ReasoningStepData {
    icon: string
    title: string
    status: 'pending' | 'active' | 'complete'
    summary?: string
    details?: React.ReactNode
    timestamp?: string
}

interface ChatGPTReasoningProps {
    steps: ReasoningStepData[]
    isLoading?: boolean
}

export function ChatGPTReasoning({ steps, isLoading = false }: ChatGPTReasoningProps) {
    const [expandedSteps, setExpandedSteps] = useState<Set<number>>(new Set())

    const toggleStep = (index: number) => {
        const newExpanded = new Set(expandedSteps)
        if (newExpanded.has(index)) {
            newExpanded.delete(index)
        } else {
            newExpanded.add(index)
        }
        setExpandedSteps(newExpanded)
    }

    return (
        <div className="w-full space-y-3">
            <AnimatePresence mode="popLayout">
                {steps.map((step, index) => {
                    const isExpanded = expandedSteps.has(index)
                    const isClickable = step.status === 'complete' && step.details

                    return (
                        <motion.div
                            key={index}
                            layout
                            initial={{ opacity: 0, y: 10 }}
                            animate={{ opacity: 1, y: 0 }}
                            exit={{ opacity: 0, y: -10 }}
                            transition={{ duration: 0.2 }}
                            className={`
                relative overflow-hidden rounded-lg border-2 transition-all
                ${step.status === 'active'
                                    ? 'border-primary/30 bg-gradient-to-r from-primary/5 via-secondary/5 to-accent/5'
                                    : step.status === 'complete'
                                        ? 'border-green-500/20 bg-card/50'
                                        : 'border-border/50 bg-card/30'
                                }
              `}
                        >
                            {/* Main step header */}
                            <div
                                onClick={() => isClickable && toggleStep(index)}
                                className={`
                  flex items-center gap-3 p-4
                  ${isClickable ? 'cursor-pointer hover:bg-muted/30 transition-colors' : ''}
                `}
                            >
                                {/* Icon */}
                                <div className="flex-shrink-0">
                                    {step.status === 'active' && (
                                        <motion.div
                                            animate={{ rotate: 360 }}
                                            transition={{ duration: 1, repeat: Infinity, ease: "linear" }}
                                        >
                                            <Loader2 className="h-5 w-5 text-primary" />
                                        </motion.div>
                                    )}
                                    {step.status === 'complete' && (
                                        <motion.div
                                            initial={{ scale: 0, rotate: -180 }}
                                            animate={{ scale: 1, rotate: 0 }}
                                            transition={{ type: "spring", duration: 0.5 }}
                                            className="w-5 h-5 rounded-full bg-green-500 flex items-center justify-center"
                                        >
                                            <Check className="h-3 w-3 text-white" />
                                        </motion.div>
                                    )}
                                    {step.status === 'pending' && (
                                        <div className="w-5 h-5 rounded-full border-2 border-dashed border-muted-foreground/30" />
                                    )}
                                </div>

                                {/* Title and summary */}
                                <div className="flex-1 min-w-0">
                                    <div className="flex items-center gap-2">
                                        <span className="text-lg">{step.icon}</span>
                                        <h4 className={`font-medium ${step.status === 'active' ? 'text-primary' : 'text-foreground'
                                            }`}>
                                            {step.title}
                                        </h4>
                                    </div>
                                    {step.summary && (
                                        <p className="text-sm text-muted-foreground mt-1">
                                            {step.summary}
                                        </p>
                                    )}
                                </div>

                                {/* Expand icon */}
                                {isClickable && (
                                    <motion.div
                                        animate={{ rotate: isExpanded ? 90 : 0 }}
                                        transition={{ duration: 0.2 }}
                                    >
                                        <ChevronRight className="h-5 w-5 text-muted-foreground" />
                                    </motion.div>
                                )}

                                {/* Timestamp */}
                                {step.timestamp && (
                                    <span className="text-xs text-muted-foreground">
                                        {step.timestamp}
                                    </span>
                                )}
                            </div>

                            {/* Expandable details */}
                            <AnimatePresence>
                                {isExpanded && step.details && (
                                    <motion.div
                                        initial={{ height: 0, opacity: 0 }}
                                        animate={{ height: "auto", opacity: 1 }}
                                        exit={{ height: 0, opacity: 0 }}
                                        transition={{ duration: 0.2 }}
                                        className="overflow-hidden"
                                    >
                                        <div className="px-4 pb-4 pt-2 border-t border-border/50">
                                            {step.details}
                                        </div>
                                    </motion.div>
                                )}
                            </AnimatePresence>

                            {/* Active step bottom glow */}
                            {step.status === 'active' && (
                                <motion.div
                                    className="absolute bottom-0 left-0 right-0 h-0.5 bg-gradient-to-r from-primary via-secondary to-accent"
                                    animate={{ opacity: [0.3, 1, 0.3] }}
                                    transition={{ duration: 2, repeat: Infinity, ease: "easeInOut" }}
                                />
                            )}
                        </motion.div>
                    )
                })}
            </AnimatePresence>
        </div>
    )
}
