import React, { useState, useCallback } from 'react';
import {
  View,
  Text,
  StyleSheet,
  TouchableOpacity,
  Image,
  ScrollView,
  Alert,
  ActivityIndicator,
  SafeAreaView,
  KeyboardAvoidingView,
  Platform
} from 'react-native';
import * as ImagePicker from 'expo-image-picker';
import { StatusBar } from 'expo-status-bar';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { Ionicons } from '@expo/vector-icons';
import axios from 'axios';

const API_BASE_URL = process.env.EXPO_PUBLIC_BACKEND_URL || '';

interface DiagnosisResult {
  id: string;
  disease_name: string;
  confidence: number;
  symptoms: string[];
  treatment: string;
  prevention: string[];
  timestamp: string;
}

const PlantTypeButton = ({ title, selected, onPress, icon }: {
  title: string;
  selected: boolean;
  onPress: () => void;
  icon: string;
}) => (
  <TouchableOpacity 
    style={[styles.plantTypeButton, selected && styles.selectedButton]}
    onPress={onPress}
  >
    <Ionicons 
      name={icon as any} 
      size={24} 
      color={selected ? '#fff' : '#4CAF50'} 
    />
    <Text style={[styles.plantTypeText, selected && styles.selectedText]}>
      {title}
    </Text>
  </TouchableOpacity>
);

export default function PlantDiagnosisApp() {
  const [selectedImage, setSelectedImage] = useState<string | null>(null);
  const [selectedPlantType, setSelectedPlantType] = useState<string>('');
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [diagnosisResult, setDiagnosisResult] = useState<DiagnosisResult | null>(null);
  const insets = useSafeAreaInsets();

  const plantTypes = [
    { key: 'فواكه', title: 'فواكه', icon: 'leaf-outline' },
    { key: 'خضروات', title: 'خضروات', icon: 'nutrition-outline' },
    { key: 'بقوليات', title: 'بقوليات', icon: 'flower-outline' }
  ];

  const requestPermissions = async () => {
    const { status } = await ImagePicker.requestMediaLibraryPermissionsAsync();
    if (status !== 'granted') {
      Alert.alert('خطأ', 'نحتاج إلى إذن للوصول إلى المعرض لتحديد الصور');
      return false;
    }
    return true;
  };

  const pickImage = async () => {
    const hasPermission = await requestPermissions();
    if (!hasPermission) return;

    try {
      const result = await ImagePicker.launchImageLibraryAsync({
        mediaTypes: ImagePicker.MediaTypeOptions.Images,
        allowsEditing: true,
        aspect: [1, 1],
        quality: 0.8,
        base64: true,
      });

      if (!result.canceled && result.assets[0]) {
        const asset = result.assets[0];
        setSelectedImage(asset.uri);
        setDiagnosisResult(null);
      }
    } catch (error) {
      Alert.alert('خطأ', 'حدث خطأ أثناء اختيار الصورة');
    }
  };

  const takePhoto = async () => {
    const { status } = await ImagePicker.requestCameraPermissionsAsync();
    if (status !== 'granted') {
      Alert.alert('خطأ', 'نحتاج إلى إذن للوصول إلى الكاميرا');
      return;
    }

    try {
      const result = await ImagePicker.launchCameraAsync({
        allowsEditing: true,
        aspect: [1, 1],
        quality: 0.8,
        base64: true,
      });

      if (!result.canceled && result.assets[0]) {
        const asset = result.assets[0];
        setSelectedImage(asset.uri);
        setDiagnosisResult(null);
      }
    } catch (error) {
      Alert.alert('خطأ', 'حدث خطأ أثناء التقاط الصورة');
    }
  };

  const analyzeImage = async () => {
    if (!selectedImage || !selectedPlantType) {
      Alert.alert('تنبيه', 'يرجى اختيار صورة ونوع النبات');
      return;
    }

    setIsAnalyzing(true);
    
    try {
      // Convert image to base64
      const response = await fetch(selectedImage);
      const blob = await response.blob();
      const reader = new FileReader();
      
      reader.onloadend = async () => {
        try {
          const base64data = reader.result as string;
          
          const diagnosisResponse = await axios.post(`${API_BASE_URL}/api/diagnose`, {
            plant_type: selectedPlantType,
            image_base64: base64data,
            user_id: 'user_123' // In real app, this would come from authentication
          });

          setDiagnosisResult(diagnosisResponse.data);
        } catch (error) {
          console.error('Analysis error:', error);
          Alert.alert('خطأ', 'حدث خطأ أثناء تحليل الصورة. يرجى المحاولة مرة أخرى');
        } finally {
          setIsAnalyzing(false);
        }
      };
      
      reader.readAsDataURL(blob);
    } catch (error) {
      console.error('Image processing error:', error);
      Alert.alert('خطأ', 'حدث خطأ أثناء معالجة الصورة');
      setIsAnalyzing(false);
    }
  };

  const resetAnalysis = () => {
    setSelectedImage(null);
    setSelectedPlantType('');
    setDiagnosisResult(null);
  };

  return (
    <SafeAreaView style={[styles.container, { paddingTop: insets.top }]}>
      <StatusBar style="light" backgroundColor="#2E7D32" />
      <KeyboardAvoidingView 
        style={styles.container} 
        behavior={Platform.OS === 'ios' ? 'padding' : 'height'}
      >
        {/* Header */}
        <View style={styles.header}>
          <Ionicons name="leaf" size={28} color="#fff" />
          <Text style={styles.headerTitle}>تشخيص أمراض النباتات</Text>
          <TouchableOpacity onPress={resetAnalysis}>
            <Ionicons name="refresh-outline" size={24} color="#fff" />
          </TouchableOpacity>
        </View>

        <ScrollView style={styles.content} showsVerticalScrollIndicator={false}>
          {/* Plant Type Selection */}
          <View style={styles.section}>
            <Text style={styles.sectionTitle}>اختر نوع النبات</Text>
            <View style={styles.plantTypeContainer}>
              {plantTypes.map((type) => (
                <PlantTypeButton
                  key={type.key}
                  title={type.title}
                  icon={type.icon}
                  selected={selectedPlantType === type.key}
                  onPress={() => setSelectedPlantType(type.key)}
                />
              ))}
            </View>
          </View>

          {/* Image Selection */}
          <View style={styles.section}>
            <Text style={styles.sectionTitle}>التقط أو اختر صورة النبات</Text>
            
            {selectedImage ? (
              <View style={styles.imageContainer}>
                <Image source={{ uri: selectedImage }} style={styles.selectedImage} />
                <View style={styles.imageActions}>
                  <TouchableOpacity style={styles.actionButton} onPress={takePhoto}>
                    <Ionicons name="camera" size={20} color="#fff" />
                    <Text style={styles.actionButtonText}>كاميرا</Text>
                  </TouchableOpacity>
                  <TouchableOpacity style={styles.actionButton} onPress={pickImage}>
                    <Ionicons name="images" size={20} color="#fff" />
                    <Text style={styles.actionButtonText}>معرض</Text>
                  </TouchableOpacity>
                </View>
              </View>
            ) : (
              <View style={styles.imagePlaceholder}>
                <Ionicons name="image-outline" size={64} color="#ccc" />
                <Text style={styles.placeholderText}>اختر صورة للنبات</Text>
                <View style={styles.imageActions}>
                  <TouchableOpacity style={styles.actionButton} onPress={takePhoto}>
                    <Ionicons name="camera" size={20} color="#fff" />
                    <Text style={styles.actionButtonText}>كاميرا</Text>
                  </TouchableOpacity>
                  <TouchableOpacity style={styles.actionButton} onPress={pickImage}>
                    <Ionicons name="images" size={20} color="#fff" />
                    <Text style={styles.actionButtonText}>معرض</Text>
                  </TouchableOpacity>
                </View>
              </View>
            )}
          </View>

          {/* Analyze Button */}
          <TouchableOpacity
            style={[
              styles.analyzeButton,
              (!selectedImage || !selectedPlantType || isAnalyzing) && styles.disabledButton
            ]}
            onPress={analyzeImage}
            disabled={!selectedImage || !selectedPlantType || isAnalyzing}
          >
            {isAnalyzing ? (
              <>
                <ActivityIndicator size="small" color="#fff" />
                <Text style={styles.analyzeButtonText}>جاري التحليل...</Text>
              </>
            ) : (
              <>
                <Ionicons name="search" size={24} color="#fff" />
                <Text style={styles.analyzeButtonText}>تحليل الصورة</Text>
              </>
            )}
          </TouchableOpacity>

          {/* Results */}
          {diagnosisResult && (
            <View style={styles.resultsContainer}>
              <Text style={styles.resultsTitle}>نتائج التشخيص</Text>
              
              <View style={styles.resultCard}>
                <View style={styles.resultHeader}>
                  <Ionicons name="medical" size={24} color="#f44336" />
                  <Text style={styles.diseaseTitle}>{diagnosisResult.disease_name}</Text>
                </View>
                
                <View style={styles.confidenceContainer}>
                  <Text style={styles.confidenceLabel}>مستوى الثقة:</Text>
                  <Text style={styles.confidenceValue}>
                    {Math.round(diagnosisResult.confidence * 100)}%
                  </Text>
                </View>

                <View style={styles.treatmentContainer}>
                  <Text style={styles.treatmentTitle}>العلاج والتوصيات:</Text>
                  <Text style={styles.treatmentText}>{diagnosisResult.treatment}</Text>
                </View>

                {diagnosisResult.prevention && diagnosisResult.prevention.length > 0 && (
                  <View style={styles.preventionContainer}>
                    <Text style={styles.preventionTitle}>طرق الوقاية:</Text>
                    {diagnosisResult.prevention.map((prevention, index) => (
                      <Text key={index} style={styles.preventionItem}>
                        • {prevention}
                      </Text>
                    ))}
                  </View>
                )}
              </View>
            </View>
          )}

          {/* Tips */}
          <View style={styles.tipsContainer}>
            <Text style={styles.tipsTitle}>نصائح للحصول على أفضل النتائج:</Text>
            <Text style={styles.tipItem}>• التقط الصورة في إضاءة جيدة</Text>
            <Text style={styles.tipItem}>• تأكد من وضوح الأوراق أو الثمار المصابة</Text>
            <Text style={styles.tipItem}>• قرب الكاميرا من المنطقة المصابة</Text>
            <Text style={styles.tipItem}>• تجنب الصور الضبابية أو المظلمة</Text>
          </View>
        </ScrollView>
      </KeyboardAvoidingView>
    </SafeAreaView>
  );
}

const styles = StyleSheet.create({
  container: {
    flex: 1,
    backgroundColor: '#f5f5f5',
  },
  header: {
    backgroundColor: '#4CAF50',
    paddingVertical: 16,
    paddingHorizontal: 20,
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    elevation: 4,
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 2 },
    shadowOpacity: 0.25,
    shadowRadius: 3.84,
  },
  headerTitle: {
    fontSize: 20,
    fontWeight: 'bold',
    color: '#fff',
    textAlign: 'center',
    flex: 1,
  },
  content: {
    flex: 1,
    padding: 20,
  },
  section: {
    marginBottom: 24,
  },
  sectionTitle: {
    fontSize: 18,
    fontWeight: '600',
    color: '#333',
    marginBottom: 12,
    textAlign: 'right',
  },
  plantTypeContainer: {
    flexDirection: 'row',
    justifyContent: 'space-around',
    flexWrap: 'wrap',
  },
  plantTypeButton: {
    backgroundColor: '#fff',
    paddingVertical: 16,
    paddingHorizontal: 20,
    borderRadius: 12,
    borderWidth: 2,
    borderColor: '#4CAF50',
    alignItems: 'center',
    minWidth: 100,
    margin: 4,
  },
  selectedButton: {
    backgroundColor: '#4CAF50',
  },
  plantTypeText: {
    marginTop: 8,
    fontSize: 14,
    fontWeight: '500',
    color: '#4CAF50',
  },
  selectedText: {
    color: '#fff',
  },
  imagePlaceholder: {
    backgroundColor: '#fff',
    borderRadius: 12,
    padding: 40,
    alignItems: 'center',
    borderWidth: 2,
    borderColor: '#e0e0e0',
    borderStyle: 'dashed',
  },
  imageContainer: {
    backgroundColor: '#fff',
    borderRadius: 12,
    padding: 16,
    alignItems: 'center',
  },
  selectedImage: {
    width: 250,
    height: 250,
    borderRadius: 12,
    marginBottom: 16,
  },
  placeholderText: {
    marginTop: 12,
    fontSize: 16,
    color: '#666',
    marginBottom: 20,
  },
  imageActions: {
    flexDirection: 'row',
    gap: 12,
  },
  actionButton: {
    backgroundColor: '#4CAF50',
    flexDirection: 'row',
    alignItems: 'center',
    paddingVertical: 12,
    paddingHorizontal: 16,
    borderRadius: 8,
    gap: 8,
  },
  actionButtonText: {
    color: '#fff',
    fontSize: 14,
    fontWeight: '500',
  },
  analyzeButton: {
    backgroundColor: '#2196F3',
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    paddingVertical: 16,
    borderRadius: 12,
    marginBottom: 24,
    gap: 8,
  },
  disabledButton: {
    backgroundColor: '#ccc',
  },
  analyzeButtonText: {
    color: '#fff',
    fontSize: 18,
    fontWeight: '600',
  },
  resultsContainer: {
    marginBottom: 24,
  },
  resultsTitle: {
    fontSize: 20,
    fontWeight: 'bold',
    color: '#333',
    marginBottom: 16,
    textAlign: 'right',
  },
  resultCard: {
    backgroundColor: '#fff',
    borderRadius: 12,
    padding: 20,
    elevation: 2,
    shadowColor: '#000',
    shadowOffset: { width: 0, height: 1 },
    shadowOpacity: 0.22,
    shadowRadius: 2.22,
  },
  resultHeader: {
    flexDirection: 'row',
    alignItems: 'center',
    marginBottom: 16,
    gap: 12,
  },
  diseaseTitle: {
    fontSize: 18,
    fontWeight: 'bold',
    color: '#f44336',
    flex: 1,
    textAlign: 'right',
  },
  confidenceContainer: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: 16,
    paddingVertical: 8,
    paddingHorizontal: 12,
    backgroundColor: '#f0f0f0',
    borderRadius: 8,
  },
  confidenceLabel: {
    fontSize: 14,
    color: '#666',
  },
  confidenceValue: {
    fontSize: 16,
    fontWeight: 'bold',
    color: '#4CAF50',
  },
  treatmentContainer: {
    marginBottom: 16,
  },
  treatmentTitle: {
    fontSize: 16,
    fontWeight: '600',
    color: '#333',
    marginBottom: 8,
    textAlign: 'right',
  },
  treatmentText: {
    fontSize: 14,
    color: '#555',
    lineHeight: 22,
    textAlign: 'right',
  },
  preventionContainer: {
    marginTop: 16,
  },
  preventionTitle: {
    fontSize: 16,
    fontWeight: '600',
    color: '#333',
    marginBottom: 8,
    textAlign: 'right',
  },
  preventionItem: {
    fontSize: 14,
    color: '#555',
    marginBottom: 4,
    textAlign: 'right',
  },
  tipsContainer: {
    backgroundColor: '#fff',
    borderRadius: 12,
    padding: 16,
    marginBottom: 24,
  },
  tipsTitle: {
    fontSize: 16,
    fontWeight: '600',
    color: '#333',
    marginBottom: 12,
    textAlign: 'right',
  },
  tipItem: {
    fontSize: 14,
    color: '#666',
    marginBottom: 6,
    textAlign: 'right',
  },
});