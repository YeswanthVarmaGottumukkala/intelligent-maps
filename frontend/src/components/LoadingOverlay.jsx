import { motion } from 'framer-motion';
import { Route, Loader2 } from 'lucide-react';
import './LoadingOverlay.css';

function LoadingOverlay() {
    return (
        <motion.div
            className="loading-overlay"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
        >
            <div className="loading-content glass">
                <div className="loading-icon">
                    <Route size={32} />
                    <div className="loading-spinner">
                        <Loader2 size={60} />
                    </div>
                </div>
                <h3>Planning Your Trip</h3>
                <p>Analyzing routes and finding the best stops...</p>
                <div className="loading-steps">
                    <motion.div
                        className="loading-step"
                        initial={{ opacity: 0 }}
                        animate={{ opacity: 1 }}
                        transition={{ delay: 0.2 }}
                    >
                        <span className="step-dot active"></span>
                        Computing optimal route
                    </motion.div>
                    <motion.div
                        className="loading-step"
                        initial={{ opacity: 0 }}
                        animate={{ opacity: 1 }}
                        transition={{ delay: 0.5 }}
                    >
                        <span className="step-dot"></span>
                        Analyzing your instructions
                    </motion.div>
                    <motion.div
                        className="loading-step"
                        initial={{ opacity: 0 }}
                        animate={{ opacity: 1 }}
                        transition={{ delay: 0.8 }}
                    >
                        <span className="step-dot"></span>
                        Finding best stops
                    </motion.div>
                </div>
            </div>
        </motion.div>
    );
}

export default LoadingOverlay;
