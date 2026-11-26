import React from 'react';
import ReactDOM from 'react-dom/client';
import '@fontsource-variable/space-grotesk';
import '@fontsource-variable/inter';
import '@fontsource-variable/jetbrains-mono';
import './styles/globals.css';
import { App } from './App';

const root = document.getElementById('root');
if (!root) throw new Error('Missing root element');
ReactDOM.createRoot(root).render(<React.StrictMode><App /></React.StrictMode>);
