import {
  Car,
  Cpu,
  Fuel,
  Pill,
  Plane,
  Shirt,
  ShoppingCart,
  Sparkles,
  Utensils,
} from 'lucide-react';

interface CategoryIconProps {
  icon: string;
  size?: number;
}

export function CategoryIcon({ icon, size = 18 }: CategoryIconProps) {
  switch (icon) {
    case 'shopping-cart':
      return <ShoppingCart size={size} />;
    case 'utensils':
      return <Utensils size={size} />;
    case 'car':
      return <Car size={size} />;
    case 'fuel':
      return <Fuel size={size} />;
    case 'pill':
      return <Pill size={size} />;
    case 'cpu':
      return <Cpu size={size} />;
    case 'plane':
      return <Plane size={size} />;
    case 'shirt':
      return <Shirt size={size} />;
    case 'sparkles':
    default:
      return <Sparkles size={size} />;
  }
}
