import React from 'react';
import { createRoot } from 'react-dom/client';
import '@fontsource-variable/geist';
import '@fontsource-variable/geist-mono';
import './design/base.css';
import './design/components.css';
import { App } from './App';

const root=document.getElementById('root');
if (!root) throw new Error('TrialBridge root element is missing');
createRoot(root).render(<React.StrictMode><App /></React.StrictMode>);
