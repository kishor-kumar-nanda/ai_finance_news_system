"use client"

import { motion, AnimatePresence } from "framer-motion"
import { ChevronDown, ChevronUp, Loader2, Check } from "lucide-react"
import { useState, useEffect } from "react"

interface ReasoningStep {
    icon: string
    text: string
    status?: 'pending' | 'active' | 'complete'
    details?: string
}

interface ReasoningPanelProps {
    steps: ReasoningStep[]
    isLoading?: boolean
}

export function ReasoningPanel({ steps, isLoading = false }: ReasoningPanelProps) {
    const [isExpanded, setIsExpanded] = useState(true)
    const [typingText, setTypingText] = useState<Record<number, string>>({})

    // Typing animation effect for active steps
    useEffect(() => {
        steps.forEach((step, index) => {
            if (step.status === 'active' && step.text) {
                let currentCharIndex = 0
                const interval = setInterval(() => {
                    if (currentCharIndex <= step.text.length) {
                        setTypingText(prev => ({
                            ...prev,
                            [index]: step.text.substring(0, currentCharIndex)
                        }))
                        currentCharIndex++
                    } else {
                        clearInterval(interval)
                    }
                }, 30) // Typing speed

                return () => clearInterval(interval)
            }
        })
    }, [steps])

    const activeStepIndex = steps.findIndex(s => s.status === 'active')
    const completedCount = steps.filter(s => s.status === 'complete').length

    return (
        <motion.div
            initial={{ opacity: 0, y: -20 }}
            animate={{ opacity: 1, y: 0 }}
            className="w-full"
        >
            {/* Header */}
            <div className="flex items-center justify-between mb-3">
                <h3 className="text-lg font-semibold flex items-center gap-2">
                    <motion.span
                        className="text-2xl"
                        animate={isLoading ? {
                            rotate: [0, 10, -10, 0],
                            scale: [1, 1.1, 1]
                        } : {}}
                        transition={{
                            duration: 0.6,
                            repeat: isLoading ? Infinity : 0,
                            repeatDelay: 0.2
                        }}
                    >
                        🧠
                    </motion.span>
                    AI Reasoning
                    {steps.length > 0 && (
                        <span className="text-sm font-normal text-muted-foreground">
                            ({completedCount}/{steps.length})
                        </span>
                    )}
                </h3>

                <button
                    onClick={() => setIsExpanded(!isExpanded)}
                    className="flex items-center gap-1 text-sm text-muted-foreground hover:text-foreground transition-colors"
                >
                    {isExpanded ? (
                        <>
                            <ChevronUp className="h-4 w-4" />
                            Collapse
                        </>
                    ) : (
                        <>
                            <ChevronDown className="h-4 w-4" />
                            Expand
                        </>
                    )}
                </button>
            </div>

            {/* Progress Bar */}
            <div className="mb-3 h-1.5 w-full rounded-full bg-card overflow-hidden">
                <motion.div
                    className="h-full bg-gradient-to-r from-primary via-secondary to-accent"
                    initial={{ width: 0 }}
                    animate={{
                        width: steps.length > 0 ? `${(completedCount / steps.length) * 100}%` : 0
                    }}
                    transition={{ duration: 0.5, ease: "easeOut" }}
                />
            </div>

            {/* Steps Container */}
            <AnimatePresence>
                {isExpanded && (
                    <motion.div
                        initial={{ height: 0, opacity: 0 }}
                        animate={{ height: "auto", opacity: 1 }}
                        exit={{ height: 0, opacity: 0 }}
                        transition={{ duration: 0.3 }}
                        className="overflow-hidden"
                    >
                        <div className="relative rounded-xl border-2 border-border bg-gradient-to-br from-card/95 to-card/80 backdrop-blur-sm shadow-lg overflow-hidden">
                            {/* Animated background gradient */}
                            <div className="absolute inset-0 bg-gradient-to-br from-primary/5 via-secondary/5 to-accent/5 opacity-50" />

                            {/* Steps */}
                            <div className="relative max-h-[220px] overflow-y-auto p-4 space-y-3 scrollbar-thin scrollbar-thumb-primary/20 scrollbar-track-transparent">
                                <AnimatePresence mode="popLayout">
                                    {steps.map((step, index) => (
                                        <motion.div
                                            key={index}
                                            layout
                                            initial={{ opacity: 0, x: -20, scale: 0.95 }}
                                            animate={{ opacity: 1, x: 0, scale: 1 }}
                                            exit={{ opacity: 0, x: 20, scale: 0.95 }}
                                            transition={{
                                                duration: 0.3,
                                                delay: index * 0.05,
                                                layout: { duration: 0.3 }
                                            }}
                                            className={`
                        flex items-start gap-3 p-3 rounded-lg transition-all
                        ${step.status === 'active'
                                                    ? 'bg-gradient-to-r from-primary/10 via-secondary/10 to-accent/10 shadow-md scale-[1.02]'
                                                    : step.status === 'complete'
                                                        ? 'bg-muted/30'
                                                        : 'bg-muted/10'
                                                }
                      `}
                                        >
                                            {/* Icon with animation */}
                                            <motion.div
                                                className="flex-shrink-0 text-xl"
                                                animate={step.status === 'active' ? {
                                                    scale: [1, 1.2, 1],
                                                    rotate: [0, 5, -5, 0]
                                                } : {}}
                                                transition={{
                                                    duration: 1,
                                                    repeat: step.status === 'active' ? Infinity : 0,
                                                    repeatDelay: 0.5
                                                }}
                                            >
                                                {step.icon}
                                            </motion.div>

                                            {/* Text with typing effect */}
                                            <div className="flex-1 min-w-0">
                                                <span className={`text-sm block ${step.status === 'complete'
                                                        ? 'text-foreground/80'
                                                        : step.status === 'active'
                                                            ? 'text-foreground font-medium'
                                                            : 'text-muted-foreground'
                                                    }`}>
                                                    {step.status === 'active' && typingText[index] !== undefined
                                                        ? typingText[index]
                                                        : step.text
                                                    }
                                                    {step.status === 'active' && typingText[index] !== undefined && typingText[index].length < step.text.length && (
                                                        <motion.span
                                                            animate={{ opacity: [1, 0] }}
                                                            transition={{ duration: 0.5, repeat: Infinity }}
                                                            className="inline-block w-1 h-4 ml-0.5 bg-primary"
                                                        />
                                                    )}
                                                </span>

                                                {step.details && (
                                                    <motion.p
                                                        initial={{ opacity: 0, height: 0 }}
                                                        animate={{ opacity: 1, height: "auto" }}
                                                        className="text-xs text-muted-foreground mt-1"
                                                    >
                                                        {step.details}
                                                    </motion.p>
                                                )}
                                            </div>

                                            {/* Status indicator */}
                                            <div className="flex-shrink-0">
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
                                                {step.status === 'active' && (
                                                    <motion.div
                                                        animate={{ rotate: 360 }}
                                                        transition={{ duration: 1, repeat: Infinity, ease: "linear" }}
                                                    >
                                                        <Loader2 className="h-5 w-5 text-primary" />
                                                    </motion.div>
                                                )}
                                                {step.status === 'pending' && (
                                                    <div className="w-5 h-5 rounded-full border-2 border-dashed border-muted-foreground/30" />
                                                )}
                                            </div>
                                        </motion.div>
                                    ))}
                                </AnimatePresence>
                            </div>

                            {/* Bottom glow effect for active state */}
                            {activeStepIndex >= 0 && (
                                <motion.div
                                    className="absolute bottom-0 left-0 right-0 h-1 bg-gradient-to-r from-primary via-secondary to-accent"
                                    animate={{
                                        opacity: [0.5, 1, 0.5],
                                    }}
                                    transition={{
                                        duration: 2,
                                        repeat: Infinity,
                                        ease: "easeInOut"
                                    }}
                                />
                            )}
                        </div>
                    </motion.div>
                )}
            </AnimatePresence>
        </motion.div>
    )
}
