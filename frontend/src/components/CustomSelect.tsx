import React, { useState, useRef, useEffect } from 'react';

// 定义选项的类型
interface Option {
  value: string;
  label: string;
}

// 定义组件的 Props 类型
interface CustomSelectProps {
  value: string;                     // 当前选中的值
  onChange: (value: string) => void; // 值变化回调
  options: Option[];                // 选项列表
  placeholder?: string;             // 占位文本（可选）
  label?: string;                   // 标签（可选）
}

const CustomSelect: React.FC<CustomSelectProps> = ({
  value,
  onChange,
  options,
  placeholder,
  label,
}) => {
  const [isOpen, setIsOpen] = useState(false);
  const [selectedLabel, setSelectedLabel] = useState(
    options.find(opt => opt.value === value)?.label || placeholder || ''
  );
  const containerRef = useRef<HTMLDivElement>(null);

  // 点击外部关闭下拉
  useEffect(() => {
    const handleClickOutside = (e: MouseEvent) => {
      if (containerRef.current && !containerRef.current.contains(e.target as Node)) {
        setIsOpen(false);
      }
    };
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  // 外部 value 变化时同步显示文本
  useEffect(() => {
    const found = options.find(opt => opt.value === value);
    setSelectedLabel(found ? found.label : placeholder || '');
  }, [value, options, placeholder]);

  const handleSelect = (option: Option) => {
    setSelectedLabel(option.label);
    onChange(option.value);
    setIsOpen(false);
  };

  return (
    <div className="custom-select-wrapper" ref={containerRef}>
      {label && <span className="custom-select-label">{label}</span>}
      <div
        className={`custom-select-trigger ${isOpen ? 'open' : ''}`}
        onClick={() => setIsOpen(!isOpen)}
      >
        <span className="selected-text">{selectedLabel || placeholder || '请选择'}</span>
        <span className={`arrow ${isOpen ? 'up' : 'down'}`}>▾</span>
      </div>
      {isOpen && (
        <ul className="custom-select-options">
          {options.map((option) => (
      <li
        key={option.value}
        className={`option-item ${value === option.value ? 'selected' : ''}`}
        onMouseDown={(e) => {
          e.stopPropagation();  // 阻止冒泡
          e.preventDefault();   // 阻止默认行为（如焦点转移）
          handleSelect(option);
        }}
      >
        {option.label}
      </li>
          ))}
        </ul>
      )}
    </div>
  );
};

export default CustomSelect;