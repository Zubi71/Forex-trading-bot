import { initializeApp } from "firebase/app";
import { getAuth } from "firebase/auth";
import { getAnalytics } from "firebase/analytics";

// Your web app's Firebase configuration
const firebaseConfig = {
  apiKey: "AIzaSyCo3xZYmDkJDBBfwRXf9vIXdSuk__jEWSE",
  authDomain: "forwxx-trading-bot.firebaseapp.com",
  projectId: "forwxx-trading-bot",
  storageBucket: "forwxx-trading-bot.firebasestorage.app",
  messagingSenderId: "939174351659",
  appId: "1:939174351659:web:37a26113c2c4efd27e2b6e",
  measurementId: "G-1SL6BXWETR"
};

// Initialize Firebase
const app = initializeApp(firebaseConfig);
export const auth = getAuth(app);
export const analytics = typeof window !== 'undefined' ? getAnalytics(app) : null;
