import { Canvas, useFrame, useThree } from '@react-three/fiber';
import { EffectComposer, Bloom } from '@react-three/postprocessing';
import { useEffect, useMemo, useRef, useState } from 'react';
import * as THREE from 'three';

function Network(): React.JSX.Element {
  const group = useRef<THREE.Group>(null);
  const ring  = useRef<THREE.Mesh>(null);
  const { pointer, size } = useThree();
  const [visible, setVisible] = useState(true);

  const { positions, connections } = useMemo(() => {
    const nodes: THREE.Vector3[] = [];
    const count = 180;
    for (let i = 0; i < count; i++) {
      const y      = 1 - (i / (count - 1)) * 2;
      const radius = Math.sqrt(1 - y * y);
      const angle  = Math.PI * (3 - Math.sqrt(5)) * i;
      nodes.push(
        new THREE.Vector3(Math.cos(angle) * radius, y, Math.sin(angle) * radius)
          .multiplyScalar(2.4),
      );
    }
    const edges: number[] = [];
    for (let a = 0; a < nodes.length; a++) {
      for (let b = a + 1; b < nodes.length; b++) {
        if (nodes[a].distanceTo(nodes[b]) < 0.9) {
          edges.push(nodes[a].x, nodes[a].y, nodes[a].z, nodes[b].x, nodes[b].y, nodes[b].z);
        }
      }
    }
    return {
      positions:   new Float32Array(nodes.flatMap((n) => [n.x, n.y, n.z])),
      connections: new Float32Array(edges),
    };
  }, []);

  useEffect(() => {
    const el = document.getElementById('hero-scene');
    if (!el) return;
    const obs = new IntersectionObserver(([e]) => setVisible(e.isIntersecting));
    obs.observe(el);
    return () => obs.disconnect();
  }, []);

  useFrame((state, delta) => {
    if (!visible || !group.current) return;
    const targetX = pointer.y * 0.3;
    const targetY = pointer.x * 0.4 + state.clock.elapsedTime * 0.12;
    group.current.rotation.x = THREE.MathUtils.damp(group.current.rotation.x, targetX, 4, delta);
    group.current.rotation.y = THREE.MathUtils.damp(group.current.rotation.y, targetY, 4, delta);
    group.current.position.y = Math.sin(state.clock.elapsedTime * Math.PI * 1.1) * 0.14;
    if (ring.current) ring.current.rotation.z += delta * 0.08;
  });

  const scale = size.width ? 1 : 0.6;

  return (
    <group ref={group} scale={scale}>
      {/* nodes — amber */}
      <points>
        <bufferGeometry>
          <bufferAttribute attach="attributes-position" args={[positions, 3]} />
        </bufferGeometry>
        <pointsMaterial color="#f59e0b" size={0.065} sizeAttenuation />
      </points>

      {/* edges — emerald */}
      <lineSegments>
        <bufferGeometry>
          <bufferAttribute attach="attributes-position" args={[connections, 3]} />
        </bufferGeometry>
        <lineBasicMaterial color="#10b981" transparent opacity={0.28} />
      </lineSegments>

      {/* wireframe sphere — amber, very faint */}
      <mesh>
        <icosahedronGeometry args={[1.5, 1]} />
        <meshBasicMaterial color="#f59e0b" wireframe transparent opacity={0.12} />
      </mesh>

      {/* orbit ring — emerald */}
      <mesh ref={ring} rotation={[THREE.MathUtils.degToRad(68), 0, 0]}>
        <torusGeometry args={[3.1, 0.012, 8, 128]} />
        <meshBasicMaterial color="#10b981" transparent opacity={0.5} />
      </mesh>

      {/* second ring — amber, different tilt */}
      <mesh rotation={[THREE.MathUtils.degToRad(20), THREE.MathUtils.degToRad(45), 0]}>
        <torusGeometry args={[2.6, 0.008, 8, 100]} />
        <meshBasicMaterial color="#f59e0b" transparent opacity={0.2} />
      </mesh>
    </group>
  );
}

export function HeroScene(): React.JSX.Element {
  return (
    <div id="hero-scene" className="hero-scene">
      <Canvas
        camera={{ position: [0, 0, 6], fov: 44 }}
        dpr={[1, 1.5]}
        gl={{ antialias: true, alpha: true, powerPreference: 'high-performance' }}
        frameloop="always"
      >
        <Network />
        <EffectComposer>
          <Bloom
            intensity={0.6}
            luminanceThreshold={0.1}
            luminanceSmoothing={0.9}
            mipmapBlur
          />
        </EffectComposer>
      </Canvas>
    </div>
  );
}
