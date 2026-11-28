'use strict';

const { ApiError } = require('../errors/apiError');

function validateCheckoutInput(body) {
  if (!body || typeof body !== 'object') throw new ApiError('Bad Request', 400);

  const nome = String(body.usr || '').trim();
  const email = String(body.eml || '').trim();
  const password = body.pwd === undefined ? '' : String(body.pwd);
  const courseId = Number(body.c_id);
  const cardNumber = String(body.card || '').replace(/\s/g, '');

  if (!nome || !email || !body.c_id || !cardNumber) throw new ApiError('Bad Request', 400);
  if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) throw new ApiError('Email inválido', 400);
  if (!Number.isInteger(courseId) || courseId <= 0) throw new ApiError('Curso inválido', 400);
  if (!/^\d{13,19}$/.test(cardNumber)) throw new ApiError('Cartão inválido', 400);

  return { name: nome, email, password, courseId, cardNumber };
}

module.exports = { validateCheckoutInput };
