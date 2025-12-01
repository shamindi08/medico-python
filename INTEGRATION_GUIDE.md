"""
Example Express.js integration code

This shows how to call the ML backend from your Express backend.
"""

// example_integration.js

const axios = require('axios');

const ML_BACKEND_URL = process.env.ML_BACKEND_URL || 'http://localhost:8001';

/**
 * Optimize appointment queue
 */
async function optimizeQueue(doctorId, appointments, doctorHistoricalDelays = []) {
  try {
    const response = await axios.post(`${ML_BACKEND_URL}/ml/predict-queue`, {
      doctorId,
      currentTime: new Date().toISOString(),
      doctorHistoricalDelays,
      appointments: appointments.map(apt => ({
        appointmentId: apt._id.toString(),
        scheduledTime: apt.scheduledTime.toISOString(),
        predictedDuration: apt.estimatedDuration || 30,
        confirmed: apt.status === 'confirmed',
        patientType: apt.patientType || 'follow-up',
        createdAt: apt.createdAt.toISOString(),
        lastStatusUpdate: apt.updatedAt?.toISOString(),
        patientAge: apt.patient?.age,
        previousNoShows: apt.patient?.noShowCount || 0,
        previousDurations: apt.patient?.previousDurations || []
      }))
    });

    return response.data;
  } catch (error) {
    console.error('Error optimizing queue:', error.message);
    throw error;
  }
}

/**
 * Predict appointment duration
 */
async function predictDuration(appointmentData) {
  try {
    const response = await axios.post(`${ML_BACKEND_URL}/ml/predict-duration`, {
      patientType: appointmentData.patientType,
      patientAge: appointmentData.patientAge,
      timeOfDay: new Date(appointmentData.scheduledTime).getHours(),
      dayOfWeek: new Date(appointmentData.scheduledTime).getDay(),
      previousDurations: appointmentData.previousDurations || []
    });

    return response.data.predictedDuration;
  } catch (error) {
    console.error('Error predicting duration:', error.message);
    return 30; // Default duration
  }
}

/**
 * Predict doctor delay
 */
async function predictDoctorDelay(doctorId, patientsWaiting, scheduledAppointments) {
  try {
    const doctor = await Doctor.findById(doctorId);
    
    const response = await axios.post(`${ML_BACKEND_URL}/ml/doctor-delay`, {
      doctorId: doctorId.toString(),
      currentTime: new Date().toISOString(),
      patientsWaiting,
      historicalDelays: doctor.historicalDelays || [],
      scheduledAppointments,
      averageAppointmentDuration: 30
    });

    return response.data.predictedDelay;
  } catch (error) {
    console.error('Error predicting delay:', error.message);
    return 5; // Default delay
  }
}

/**
 * Log appointment outcomes
 */
async function logOutcome(appointmentData) {
  try {
    await axios.post(`${ML_BACKEND_URL}/ml/log-outcomes`, {
      outcomes: [{
        appointmentId: appointmentData._id.toString(),
        doctorId: appointmentData.doctor.toString(),
        scheduledTime: appointmentData.scheduledTime.toISOString(),
        actualStartTime: appointmentData.actualStartTime.toISOString(),
        actualEndTime: appointmentData.actualEndTime.toISOString(),
        wasNoShow: appointmentData.status === 'no-show',
        wasCancelled: appointmentData.status === 'cancelled',
        actualDuration: Math.round((appointmentData.actualEndTime - appointmentData.actualStartTime) / 60000),
        predictedDuration: appointmentData.estimatedDuration
      }]
    });

    console.log('Outcome logged successfully');
  } catch (error) {
    console.error('Error logging outcome:', error.message);
  }
}

/**
 * Example: Integrate with appointment booking
 */
async function bookAppointmentWithML(appointmentData) {
  // 1. Predict duration
  const predictedDuration = await predictDuration(appointmentData);
  appointmentData.estimatedDuration = predictedDuration;

  // 2. Save appointment
  const appointment = await Appointment.create(appointmentData);

  // 3. Get doctor's current appointments
  const doctorAppointments = await Appointment.find({
    doctor: appointmentData.doctor,
    scheduledTime: { $gte: new Date() },
    status: { $in: ['scheduled', 'confirmed'] }
  });

  // 4. Optimize queue
  const optimizedQueue = await optimizeQueue(
    appointmentData.doctor,
    doctorAppointments,
    [] // Pass doctor's historical delays
  );

  // 5. Update appointment with predicted times
  const aptInQueue = optimizedQueue.updatedQueue.find(
    apt => apt.appointmentId === appointment._id.toString()
  );

  if (aptInQueue) {
    appointment.predictedStartTime = new Date(aptInQueue.predictedStart);
    appointment.predictedEndTime = new Date(aptInQueue.predictedEnd);
    appointment.priorityScore = aptInQueue.priorityScore;
    await appointment.save();
  }

  return appointment;
}

/**
 * Example: Complete appointment and log outcome
 */
async function completeAppointmentWithML(appointmentId) {
  const appointment = await Appointment.findById(appointmentId);
  
  appointment.status = 'completed';
  appointment.actualEndTime = new Date();
  await appointment.save();

  // Log outcome for ML training
  await logOutcome(appointment);

  return appointment;
}

/**
 * Example: Get real-time queue status
 */
async function getQueueStatus(doctorId) {
  const appointments = await Appointment.find({
    doctor: doctorId,
    scheduledTime: { $gte: new Date() },
    status: { $in: ['scheduled', 'confirmed', 'in-progress'] }
  }).populate('patient');

  // Get optimized queue from ML
  const optimizedQueue = await optimizeQueue(doctorId, appointments);

  return {
    totalAppointments: appointments.length,
    estimatedDelay: optimizedQueue.doctorDelayEstimate,
    totalDuration: optimizedQueue.totalQueueDuration,
    queue: optimizedQueue.updatedQueue
  };
}

module.exports = {
  optimizeQueue,
  predictDuration,
  predictDoctorDelay,
  logOutcome,
  bookAppointmentWithML,
  completeAppointmentWithML,
  getQueueStatus
};
