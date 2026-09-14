import React, { useState } from 'react'
import { Activity, Play, Moon, Shield, AlertOctagon } from 'lucide-react'

export default function Simulator() {
  const [activeScenario, setActiveScenario] = useState(null)
  const [riskScore, setRiskScore] = useState(0)
  const [shapFeatures, setShapFeatures] = useState([])

  const scenarios = [
    {
      id: 'safe_walk',
      name: 'Safe Daytime Walk',
      icon: <Shield className="mr-2" size={18} />,
      color: 'bg-green-600 hover:bg-green-700',
      description: 'Daytime, low crime area, steady walking pace.',
      score: 12,
      features: [
        { name: 'Time of Day (14:00)', impact: -15, type: 'decrease' },
        { name: 'Zone Crime Rate (Low)', impact: -20, type: 'decrease' },
        { name: 'Movement (Steady)', impact: -5, type: 'decrease' }
      ]
    },
    {
      id: 'night_alley',
      name: 'Night Walk in Dark Alley',
      icon: <Moon className="mr-2" size={18} />,
      color: 'bg-amber-600 hover:bg-amber-700',
      description: 'Nighttime, high crime zone boundary, erratic movement.',
      score: 78,
      features: [
        { name: 'Time of Day (02:30)', impact: 35, type: 'increase' },
        { name: 'Zone Crime Rate (High)', impact: 25, type: 'increase' },
        { name: 'Movement (Erratic)', impact: 10, type: 'increase' }
      ]
    },
    {
      id: 'gps_spoof',
      name: 'GPS Teleportation Attack',
      icon: <AlertOctagon className="mr-2" size={18} />,
      color: 'bg-red-600 hover:bg-red-700',
      description: 'Impossible travel speed detected by Trust Engine.',
      score: 95,
      features: [
        { name: 'Speed (> 1000km/h)', impact: 60, type: 'increase' },
        { name: 'Mock Location Flag', impact: 20, type: 'increase' },
        { name: 'Device Trust Score', impact: 15, type: 'increase' }
      ]
    }
  ]

  const playScenario = (scenario) => {
    setActiveScenario(scenario.id)
    setRiskScore(scenario.score)
    setShapFeatures(scenario.features)
  }

  return (
    <div className="space-y-6">
      <div className="flex justify-between items-center">
        <h2 className="text-2xl font-bold text-white flex items-center">
          <Activity className="mr-2 text-blue-500" />
          AI Telemetry Simulator
        </h2>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Controls */}
        <div className="bg-gray-800 rounded-lg border border-gray-700 shadow-xl overflow-hidden">
          <div className="p-4 border-b border-gray-700 bg-gray-800/50">
            <h3 className="font-semibold text-gray-200">Inject Telemetry Scenario</h3>
          </div>
          <div className="p-6 space-y-4">
            {scenarios.map((scenario) => (
              <button
                key={scenario.id}
                onClick={() => playScenario(scenario)}
                className={`w-full flex items-center justify-between p-4 rounded-lg transition-all ${
                  activeScenario === scenario.id ? 'ring-2 ring-blue-500 bg-gray-700' : 'bg-gray-900 hover:bg-gray-700'
                } border border-gray-600`}
              >
                <div className="text-left">
                  <div className="font-bold text-gray-100 flex items-center">
                    {scenario.icon} {scenario.name}
                  </div>
                  <div className="text-sm text-gray-400 mt-1">{scenario.description}</div>
                </div>
                <div className={`p-2 rounded-full ${scenario.color} text-white`}>
                  <Play size={16} />
                </div>
              </button>
            ))}
          </div>
        </div>

        {/* AI Output & SHAP */}
        <div className="space-y-6 flex flex-col">
          {/* Gauge */}
          <div className="bg-gray-800 rounded-lg p-6 border border-gray-700 shadow-xl flex-1 flex flex-col items-center justify-center">
            <h3 className="text-gray-400 text-sm mb-4 font-semibold uppercase tracking-wider">XGBoost Live Risk Score</h3>
            
            {/* Simple CSS Gauge */}
            <div className="relative w-48 h-48 rounded-full border-[16px] border-gray-700 flex items-center justify-center overflow-hidden">
              <div 
                className={`absolute bottom-0 w-full transition-all duration-1000 ease-in-out ${
                  riskScore > 80 ? 'bg-red-500' : riskScore > 50 ? 'bg-amber-500' : 'bg-green-500'
                }`}
                style={{ height: `${riskScore}%` }}
              ></div>
              <div className="relative z-10 flex flex-col items-center">
                <span className="text-5xl font-black text-white">{riskScore}</span>
                <span className="text-sm font-bold text-gray-900 bg-white/80 px-2 rounded mt-1">/ 100</span>
              </div>
            </div>
          </div>

          {/* SHAP Explanation */}
          <div className="bg-gray-800 rounded-lg border border-gray-700 shadow-xl overflow-hidden flex-1">
            <div className="p-4 border-b border-gray-700 bg-gray-800/50 flex justify-between items-center">
              <h3 className="font-semibold text-gray-200">SHAP Feature Explainability</h3>
              <span className="text-xs text-gray-400 bg-gray-900 px-2 py-1 rounded">Why did the AI predict this?</span>
            </div>
            <div className="p-6 space-y-4">
              {shapFeatures.length === 0 ? (
                <div className="text-center text-gray-500 py-4">Select a scenario to view feature impacts</div>
              ) : (
                shapFeatures.map((feat, idx) => (
                  <div key={idx} className="relative">
                    <div className="flex justify-between text-sm mb-1">
                      <span className="text-gray-300 font-medium">{feat.name}</span>
                      <span className={feat.type === 'increase' ? 'text-red-400' : 'text-green-400'}>
                        {feat.type === 'increase' ? '+' : ''}{feat.impact}%
                      </span>
                    </div>
                    <div className="w-full bg-gray-700 rounded-full h-2">
                      <div 
                        className={`h-2 rounded-full ${feat.type === 'increase' ? 'bg-red-500' : 'bg-green-500'}`}
                        style={{ width: `${Math.abs(feat.impact)}%` }}
                      ></div>
                    </div>
                  </div>
                ))
              )}
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
